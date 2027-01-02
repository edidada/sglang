# Issue #58770 设计：`integer` 工具参数整数值小数精确转换

- Issue：<https://github.com/sgl-project/sglang/issues/58770>
- 标题：`[Bug] [InferHunt] chat_parsing/response_parser._coerce silently rounds >2^53 whole-number decimals (e.g. 9007199254740993.0 -> 9007199254740992) for integer schemas`
- 复核状态：OPEN，无 assignee，无活跃关联 PR（评论提到的 PR #62992 已 CLOSED 且未合并）

## 1. 问题复现与现状

`python/sglang/srt/parser/chat_parsing/response_parser.py` 的 `_coerce(raw, types)` 在把工具参数字符串转换成 JSON Schema 声明的 `integer` 时，先尝试 `int(raw)`；如果失败（例如带小数点的 `"3.0"` 或 `"9007199254740993.0"`），就退回到 `float(raw)` 再取整：

```python
if type_name == "integer":
    try:
        return int(raw)
    except ValueError:
        # JSON Schema integers include whole numbers written as floats, e.g. "3.0"
        number = float(raw)
        if not number.is_integer():
            continue
        return int(number)
```

`float` 只有 53 位有效精度，`9007199254740993.0` 在转换时会被舍入为 `9007199254740992.0`，随后 `is_integer()` 依然为真，于是函数静默返回错误整数 `9007199254740992`。

最小复现（纯 CPU，不需要模型权重）：

```python
from sglang.srt.parser.beam import BEAM_RESPONSE_TEMPLATE
from sglang.srt.parser.chat_parsing import parse_response
from sglang.srt.parser.chat_parsing.response_parser import _coerce

assert _coerce("9007199254740993", ("integer",)) == 9007199254740993
assert _coerce("9007199254740993.0", ("integer",)) == 9007199254740992  # 当前错误结果
```

通过 `parse_response(..., BEAM_RESPONSE_TEMPLATE, prefix="<|start|>assistant", tools=tools)` 解析含 `record_id`（schema `integer`）的工具调用时同样可复现。问题与 `number` schema 无关，影响的是模型把整数值写成整数值小数文本时的 `integer` 参数。

## 2. 根因

1. `int(raw)` 不接受带小数点或科学计数法的整数值文本，例如 `"3.0"`、`"9007199254740993.0"`、`"1e3"`。
2. fallback 使用二进制浮点 `float(raw)`，对超过 `2**53` 的整数会丢失低位，`is_integer()` 无法发现已经发生的舍入。
3. 舍入后的 `int(number)` 直接作为成功转换返回，既不报错也不保留原文，属于静默数据损坏。

## 3. 修复方案

只在 `response_parser.py` 的 `integer` 转换路径做精确十进制解析，保持其他类型和现有合法输入行为不变：

- 引入 `from decimal import Decimal, InvalidOperation`。
- 在 `integer` 分支中保留 `int(raw)` 快速路径；失败后调用辅助函数按十进制精确解析：
  - `Decimal(raw.strip())` 解析十进制文本；解析失败（`InvalidOperation`）则继续尝试下一个候选类型 / 最终返回原文。
  - 拒绝非有限值（`NaN`、`sNaN`、`Infinity`）。
  - 用 `Decimal.as_tuple()` 检查是否为整数值：指数为负时，小数部分所有数字必须为 `0`，避免浮点舍入。
  - 限制整数位数（例如最多 4300 位）再执行 `int(Decimal)`，防止 `"1e999999999"` 这类短文本构造超大整数造成 CPU/内存放大；超过限制则视为无法转换并保持原文。
  - 对合法整数值返回精确 `int`，如 `9007199254740993`、`3`、`1000`。
- 不改变 `number` 分支和 `boolean` / `null` / `object` / `array` / `string` 分支行为。
- 更新 `response_parser.py` 相关注释，说明使用精确十进制而不是 `float` 的原因。

## 4. 测试计划

新增纯 CPU 测试 `test/registered/unit/parser/test_response_parser_integer_coercion.py`，使用 `register_cpu_ci(est_time=3, suite="base-a-test-cpu")` 注册，并保留 `if __name__ == "__main__": unittest.main()`：

1. **回归核心场景**
   - `_coerce("9007199254740993", ("integer",)) == 9007199254740993`
   - `_coerce("9007199254740993.0", ("integer",)) == 9007199254740993`
   - 负数、64 位边界整数、带前后空白/正号的整数值小数也精确转换。
2. **保持既有转换语义**
   - `"3.0"` -> `3`，`"3"` -> `3`，`"-7.000"` -> `-7`，`"1e3"` -> `1000`。
   - 非整数小数 `"3.5"`、`"9007199254740993.5"` 不转换，保持原字符串（或按多类型候选继续尝试）。
   - `"nan"`、`"inf"`、`"-inf"` 等非有限文本保持原字符串。
   - 超大指数文本（如 `"1e100000000"`）不会构造超大整数，保持原字符串且不抛异常。
3. **端到端解析路径**
   - 使用 issue 给出的 `BEAM_RESPONSE_TEMPLATE` 与 `lookup(record_id: integer)` 工具 schema，通过 `parse_response` 解析 `record_id` 为 `"9007199254740993.0"`，断言工具调用参数得到精确整数 `9007199254740993`；同时验证普通 `"42"` 与 `"3.0"` 行为不变。
4. **CI 验证**
   - 本地 Win11 与 WSL 均不编译、不运行 pytest/benchmark；提交后 push `edidada/ci` 触发 `.github/workflows/edidada-ci.yml` 的 EDIDADA CI，检查 `Compile and install SGLang from source`、`Verify build` 与 `base-a-test-cpu` 全量 CPU 单测（含新增文件日志 `passed: true`）。
