"""Merge sorted token trees by source interval."""

from __future__ import annotations

from dataclasses import dataclass
from heapq import merge

from ..token import Token


@dataclass
class _Node:
    token: Token
    stage: int
    # None keeps the original subtree and lets us reuse it without traversing it.
    children: list[_Node] | None = None

    @property
    def position(self) -> tuple[int, int]:
        return self.token.position

    def child_nodes(self) -> list[_Node]:
        if self.children is not None:
            return self.children
        return [_Node(child, self.stage) for child in self.token.sub_tokens]


class TokenMerger:
    """Merge sibling intervals while retaining each token's original extent."""

    def merge(self, previous_tokens: list[Token], new_tokens: list[Token]) -> list[Token]:
        if not previous_tokens:
            return new_tokens
        if not new_tokens:
            return previous_tokens

        roots = self._merge_siblings(
            [
                [_Node(token, 0) for token in previous_tokens],
                [_Node(token, 1) for token in new_tokens],
            ]
        )
        result: list[Token] = []
        pending = [(roots, result)]
        while pending:
            nodes, output = pending.pop()
            for node in nodes:
                token = node.token
                if node.children is None:
                    output.append(token)
                else:
                    children: list[Token] = []
                    output.append(Token(token.content, token.type, token.position, children))
                    if node.children:
                        pending.append((node.children, children))
        return result

    def _merge_siblings(self, streams: list[list[_Node]]) -> list[_Node]:
        if len(streams) < 2:
            return streams[0] if streams else []

        result: list[_Node] = []
        overlap: list[_Node] = []
        right_edge = 0
        for node in merge(*streams, key=lambda item: item.position[0]):
            start, end = node.position
            if start >= right_edge and overlap:
                result.extend(self._merge_overlap(overlap) if len(overlap) > 1 else overlap)
                overlap = []
            overlap.append(node)
            right_edge = max(right_edge, end)

        result.extend(self._merge_overlap(overlap) if len(overlap) > 1 else overlap)
        return result

    def _merge_overlap(self, nodes: list[_Node]) -> list[_Node]:
        by_position: dict[tuple[int, int], list[_Node]] = {}
        for node in nodes:
            by_position.setdefault(node.position, []).append(node)

        # Put any possible containing interval before its children, including
        # when both start at the same position.
        positions = sorted(by_position, key=lambda span: (span[0], -span[1]))
        stages = {position: {node.stage for node in matching} for position, matching in by_position.items()}
        parents = _find_parents(positions, stages)
        _keep_matching_descendants_in_their_branch(nodes, stages, parents)
        attached: dict[tuple[int, int], list[_Node]] = {}
        roots = []

        for position in reversed(positions):
            matching = by_position[position]
            incoming = attached.pop(position, [])
            incoming.reverse()
            if len(matching) == 1 and not incoming:
                node = matching[0]
            else:
                preferred = max(matching, key=lambda item: item.stage)
                streams = [children for item in matching if (children := item.child_nodes())]
                if incoming:
                    streams.append(incoming)
                node = _Node(preferred.token, preferred.stage, self._merge_siblings(streams))

            parent = parents.get(position)
            if parent is None:
                roots.append(node)
            else:
                attached.setdefault(parent, []).append(node)

        roots.reverse()
        return roots


def _keep_matching_descendants_in_their_branch(
    nodes: list[_Node],
    stages: dict[tuple[int, int], set[int]],
    parents: dict[tuple[int, int], tuple[int, int]],
) -> None:
    # Resolve an exact descendant before assigning an incoming interval to a
    # different overlapping branch. Otherwise the same span could appear twice.
    unmatched = {position for position in parents if len(stages[position]) == 1}
    if not unmatched:
        return

    branches = [node for node in nodes if node.children or node.token.sub_tokens]
    for branch in sorted(branches, key=lambda node: (node.position[1] - node.position[0], node.position[0])):
        pending = branch.child_nodes()
        while pending:
            descendant = pending.pop()
            position = descendant.position
            if position != branch.position and position in unmatched and descendant.stage not in stages[position]:
                parents[position] = branch.position
                unmatched.remove(position)
                if not unmatched:
                    return
            pending.extend(descendant.child_nodes())


def _find_parents(
    positions: list[tuple[int, int]],
    stages: dict[tuple[int, int], set[int]],
) -> dict[tuple[int, int], tuple[int, int]]:
    """Find each interval's shortest strict container from the other stage."""
    if len(positions) < 2:
        return {}

    nested = _find_nested_parents(positions, stages)
    if nested is not None:
        return nested

    # While sweeping starts, a parent must be among the intervals already
    # visited and end at or after the current end. A Fenwick tree over
    # descending ends answers that prefix-minimum query in logarithmic time.
    ranks = {end: rank for rank, end in enumerate(sorted({end for _, end in positions}, reverse=True), 1)}
    best_by_stage: list[list[tuple[int, int, int] | None]] = [[None] * (len(ranks) + 1) for _ in range(2)]
    parents = {}

    for start, end in positions:
        rank = ranks[end]
        token_stages = stages[start, end]
        enclosing = None
        for stage in token_stages:
            best = best_by_stage[1 - stage]
            index = rank
            while index:
                candidate = best[index]
                if candidate is not None and (enclosing is None or candidate < enclosing):
                    enclosing = candidate
                index -= index & -index
        if enclosing is not None:
            parents[start, end] = (enclosing[1], enclosing[2])

        candidate = (end - start, start, end)
        for stage in token_stages:
            best = best_by_stage[stage]
            index = rank
            while index < len(best):
                current = best[index]
                if current is not None and current <= candidate:
                    break
                best[index] = candidate
                index += index & -index

    return parents


def _find_nested_parents(
    positions: list[tuple[int, int]],
    stages: dict[tuple[int, int], set[int]],
) -> dict[tuple[int, int], tuple[int, int]] | None:
    """Resolve disjoint and nested intervals with stacks until a partial overlap appears."""
    active: list[list[tuple[int, int]]] = [[], []]
    parents = {}
    for position in positions:
        start, end = position
        for stack in active:
            while stack and stack[-1][1] <= start:
                stack.pop()
            if stack and stack[-1][1] < end:
                return None

        token_stages = stages[position]
        enclosing = [active[1 - stage][-1] for stage in token_stages if active[1 - stage]]
        if enclosing:
            parents[position] = min(enclosing, key=lambda span: (span[1] - span[0], span[0]))
        for stage in token_stages:
            active[stage].append(position)
    return parents
