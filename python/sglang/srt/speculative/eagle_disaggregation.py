from __future__ import annotations

from typing import TYPE_CHECKING

import torch

from sglang.srt.disaggregation.utils import get_dsa_seed_metadata_dim
from sglang.srt.layers.attention.dsa.utils import (
    should_remap_pd_dsa_seed_to_local_slots,
)
from sglang.srt.managers.overlap_utils import RelayPayload
from sglang.srt.model_executor.forward_mode import CaptureHiddenMode
from sglang.srt.runtime_context import get_schedule, get_spec
from sglang.srt.speculative.eagle_info import EagleDraftInput
from sglang.srt.utils.device import async_h2d_stack

if TYPE_CHECKING:
    from sglang.srt.managers.overlap_utils import FutureMap
    from sglang.srt.managers.schedule_batch import ScheduleBatch


def _requires_dsa_seed_for_cuda_graph(hf_config, topk: int) -> bool:
    return topk == 1 and get_dsa_seed_metadata_dim(hf_config) > 0


def pd_first_draft_proposal(topk_index: torch.Tensor, vocab_size: int) -> torch.Tensor:
    """Proposal distribution for a PD decode's first verify of a request.

    Rejection sampling verifies each draft token X against the distribution q
    it was drawn from. PD prefill hands decode the drafted tokens but not q,
    so decode proposes each received X with probability one. The verify stays
    exact: it accepts X with probability p(X) and otherwise resamples from p
    with X removed, so the committed token is distributed as p, the verify's
    target distribution. A greedy request's p is one-hot, so it accepts X
    exactly when X is the target argmax, as it would with q. A sampled one
    accepts X with probability p(X) instead of min(1, p(X) / q(X)).

    ``topk_index`` is (b, n) under top-k 1: n is 1 for single-layer EAGLE and
    the number of draft steps for multi-layer EAGLE. Returns (b, n, vocab).
    """
    probs = torch.zeros(
        (*topk_index.shape, vocab_size),
        dtype=torch.float32,
        device=topk_index.device,
    )
    probs.scatter_(-1, topk_index.unsqueeze(-1), 1.0)
    return probs


_QWEN_EAGLE_PD_ARCHITECTURES = (
    ["Qwen3_5ForConditionalGeneration"],
    ["Qwen3_5MoeForConditionalGeneration"],
    ["Qwen4ExpForConditionalGeneration"],
)


def should_snapshot_retracted_eagle_input(
    batch: ScheduleBatch, disaggregation_mode: str
) -> bool:
    """Whether a retraction must preserve this batch's EAGLE draft relay."""
    spec_algorithm = getattr(batch, "spec_algorithm", None)
    if spec_algorithm is None:
        return False
    model_config = getattr(batch, "model_config", None)
    hf_config = getattr(model_config, "hf_config", None)
    architectures = getattr(hf_config, "architectures", None)
    return (
        disaggregation_mode == "decode"
        and spec_algorithm.is_eagle()
        and not spec_algorithm.is_frozen_kv_mtp()
        and architectures in _QWEN_EAGLE_PD_ARCHITECTURES
    )


def snapshot_retracted_eagle_input(
    req,
    batch_index: int,
    batch: ScheduleBatch,
    future_map: FutureMap | None,
    *,
    overlap: bool,
) -> None:
    """Keep the latest draft relay on the request before its row is released.

    Overlap scheduling publishes the per-step draft input into ``future_map``
    buffers indexed by the request's pool row. Without overlap the current
    batch's ``spec_info`` holds the same relay by batch row.
    """
    if overlap:
        if future_map is None or future_map.topk_p_buf is None:
            return
        row = req.kv.req_pool_idx
        topk_p = future_map.topk_p_buf[row]
        topk_index = future_map.topk_index_buf[row]
        hidden_states = (
            future_map.hidden_states_buf[row]
            if future_map.hidden_states_buf is not None
            else None
        )
        draft_probs = (
            future_map.draft_probs_buf[row]
            if future_map.draft_probs_buf is not None
            else None
        )
    else:
        info = getattr(batch, "spec_info", None)
        if info is None or getattr(info, "topk_p", None) is None:
            return
        topk_p = info.topk_p[batch_index]
        topk_index = info.topk_index[batch_index]
        hidden_states = (
            info.hidden_states[batch_index]
            if getattr(info, "hidden_states", None) is not None
            else None
        )
        draft_probs = (
            info.draft_probs[batch_index]
            if getattr(info, "draft_probs", None) is not None
            else None
        )

    # Rows can be reused as soon as retraction releases the request's KV, so
    # keep owned CPU copies instead of views into the relay buffers.
    req.output_topk_p = topk_p.detach().cpu().clone()
    req.output_topk_index = topk_index.detach().cpu().clone()
    # Multi-layer EAGLE does not relay hidden states. Keep the existing
    # prefill placeholder when this algorithm does not carry that component.
    if hidden_states is not None:
        req.hidden_states_tensor = hidden_states.detach().cpu().clone()
    req.retraction_draft_probs = (
        draft_probs.detach().cpu().clone() if draft_probs is not None else None
    )


def build_eagle_disagg_draft_input(
    batch: ScheduleBatch,
    last_tokens_tensor: torch.Tensor,
    future_map: FutureMap,
) -> EagleDraftInput:
    # Adaptive spec moves the step count after publish, and this runs once per
    # prebuilt batch.
    spec = get_spec()
    num_states = spec.speculative_eagle_topk
    if spec.enable_multi_layer_eagle:
        num_states *= spec.speculative_num_steps

    topk_p = async_h2d_stack(
        [
            torch.as_tensor(req.output_topk_p[:num_states], dtype=torch.float32)
            for req in batch.reqs
        ],
        device=batch.device,
    )
    topk_index = async_h2d_stack(
        [
            torch.as_tensor(req.output_topk_index[:num_states], dtype=torch.int64)
            for req in batch.reqs
        ],
        device=batch.device,
    )
    hidden_states = async_h2d_stack(
        [req.hidden_states_tensor for req in batch.reqs], device=batch.device
    )

    dsa_topk_indices = None
    dsa_indices_list = [req.output_dsa_topk_indices for req in batch.reqs]
    if dsa_indices_list and all(t is not None for t in dsa_indices_list):
        # Metadata buffers live on the GPU under INTRA_NODE_NVLINK.
        dsa_topk_indices_cpu = torch.stack(dsa_indices_list, dim=0).cpu()
        # The remap's row checks below, on the host copy. Its slot <= 0 check needs
        # no mirror: every slot below seq_len is allocated before prebuilt.
        no_seed = torch.all(dsa_topk_indices_cpu < 0, dim=1)
        remap = should_remap_pd_dsa_seed_to_local_slots()
        if remap:
            req_to_token_row_width = batch.req_to_token_pool.row_width
            no_seed |= torch.any(
                (dsa_topk_indices_cpu < -1)
                | (dsa_topk_indices_cpu >= batch.seq_lens_cpu[:, None])
                | (dsa_topk_indices_cpu >= req_to_token_row_width),
                dim=1,
            )
        no_seed_row = bool(torch.any(no_seed))
        dsa_topk_indices = async_h2d_stack(dsa_indices_list, device=batch.device)
        if remap:
            # PD sends request-relative positions; fused TopK consumes
            # decode-local physical slots. Remap once before the draft loop/graph.
            req_to_token = batch.req_to_token_pool.req_to_token
            valid_positions = dsa_topk_indices >= 0
            gather_positions = dsa_topk_indices.clamp(
                min=0, max=req_to_token_row_width - 1
            ).to(torch.int64)
            local_slots = req_to_token[
                batch.req_pool_indices[:, None], gather_positions
            ]
            invalid_rows = torch.any(
                (dsa_topk_indices < -1)
                | (dsa_topk_indices >= batch.seq_lens[:, None])
                | (dsa_topk_indices >= req_to_token_row_width)
                # Slot 0 is the reserved padding sink; real KV allocations
                # start at 1, and untouched req-to-token entries remain 0.
                | (valid_positions & (local_slots <= 0)),
                dim=1,
            )
            local_slots.masked_fill_(~valid_positions, -1)
            local_slots.masked_fill_(invalid_rows[:, None], -1)
            dsa_topk_indices = local_slots
        if no_seed_row:
            dsa_topk_indices = None

    requires_dsa_seed_for_cuda_graph = _requires_dsa_seed_for_cuda_graph(
        batch.model_config.hf_config,
        spec.speculative_eagle_topk,
    )

    draft_probs = None
    if spec.speculative_use_rejection_sampling:
        # Single-layer verifies one (b, vocab) proposal; multi-layer verifies
        # the received (b, num_steps, vocab) chain directly.
        draft_probs = pd_first_draft_proposal(topk_index, batch.model_config.vocab_size)
        if not spec.enable_multi_layer_eagle:
            draft_probs = draft_probs[:, 0]
        for i, req in enumerate(batch.reqs):
            saved = getattr(req, "retraction_draft_probs", None)
            if saved is not None:
                draft_probs[i].copy_(saved.to(device=draft_probs.device))
                req.retraction_draft_probs = None

    spec_info = EagleDraftInput(
        topk_p=topk_p,
        topk_index=topk_index,
        draft_probs=draft_probs,
        hidden_states=hidden_states,
        bonus_tokens=last_tokens_tensor,
        dsa_topk_indices=dsa_topk_indices,
        cuda_graph_compatible=not (
            requires_dsa_seed_for_cuda_graph and dsa_topk_indices is None
        ),
    )
    spec_info.capture_hidden_mode = CaptureHiddenMode.LAST

    if get_schedule().launches_before_result:
        spec_info.future_dsa_topk_indices_available = dsa_topk_indices is not None
        spec_info.future_indices = batch.req_pool_indices
        # Seed the relay buf with the known seq_lens; publish's chained record
        # keeps the in-flight forward's fence intact (see FutureMap.publish).
        future_map.publish(spec_info.future_indices, batch.seq_lens)
        future_map.stash(
            spec_info.future_indices, RelayPayload.from_draft_input(spec_info)
        )

    return spec_info
