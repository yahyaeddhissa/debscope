"""Geometry of the dependency explorer: why-chains on the left, dependencies on the right.

Each why-chain is drawn as a row that ends at the selected package, so rows
converge on one target node. Dependencies fan out to the right of it.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum

from debscope.core.graph import PackageGraph
from debscope.core.models import DependencyChain, DepKind

MAX_DEPENDENCY_NODES = 40


class NodeRole(Enum):
    UPSTREAM = "upstream"  # a package on a why-chain, between a root and the target
    TARGET = "target"
    DOWNSTREAM = "downstream"  # a package the target depends on


@dataclass(frozen=True, slots=True)
class Geometry:
    node_width: float = 170.0
    node_height: float = 40.0
    gap: float = 36.0  # horizontal space between chain nodes
    row_gap: float = 18.0  # vertical space between rows
    link_gap: float = 120.0  # horizontal space between the target and its dependencies
    margin: float = 24.0
    header_height: float = 28.0  # room for the column captions


DEFAULT_GEOMETRY = Geometry()


@dataclass(frozen=True, slots=True)
class NodeBox:
    name: str
    role: NodeRole
    x: float
    y: float


@dataclass(frozen=True, slots=True)
class Link:
    source: NodeBox
    target: NodeBox
    kind: DepKind  # weaker kinds are drawn dashed


@dataclass(frozen=True, slots=True)
class ExplorerLayout:
    nodes: tuple[NodeBox, ...]
    links: tuple[Link, ...]
    width: float
    height: float
    node_width: float
    node_height: float
    hidden_dependencies: int


def build_explorer(
    graph: PackageGraph,
    target_name: str,
    chains: Sequence[DependencyChain],
    geometry: Geometry = DEFAULT_GEOMETRY,
) -> ExplorerLayout:
    """Place the target, its why-chains and its dependencies on a canvas."""
    dependencies = sorted(
        graph.dependencies(target_name).items(), key=lambda item: (item[1].value, item[0])
    )
    shown = dependencies[:MAX_DEPENDENCY_NODES]
    rows = max(len(chains), len(shown), 1)
    row_step = geometry.node_height + geometry.row_gap
    upstream_depth = max((len(chain.packages) - 1 for chain in chains), default=0)
    step = geometry.node_width + geometry.gap
    top = geometry.margin + geometry.header_height

    target_x = geometry.margin + upstream_depth * step
    content_height = rows * row_step - geometry.row_gap
    chain_rows = max(len(chains), 1)
    target = NodeBox(
        target_name,
        NodeRole.TARGET,
        target_x,
        top + (chain_rows * row_step - geometry.row_gap - geometry.node_height) / 2,
    )
    nodes: list[NodeBox] = [target]
    links: list[Link] = []

    for row, chain in enumerate(chains):
        boxes = _upstream_boxes(chain, top + row * row_step, target_x, step)
        nodes.extend(boxes)
        path = [*boxes, target]
        links.extend(
            Link(path[index], path[index + 1], kind) for index, kind in enumerate(chain.kinds)
        )

    downstream_x = target_x + geometry.node_width + geometry.link_gap
    for row, (name, kind) in enumerate(shown):
        box = NodeBox(name, NodeRole.DOWNSTREAM, downstream_x, top + row * row_step)
        nodes.append(box)
        links.append(Link(target, box, kind))

    right_edge = downstream_x if shown else target_x
    return ExplorerLayout(
        nodes=tuple(nodes),
        links=tuple(links),
        width=right_edge + geometry.node_width + geometry.margin,
        height=top + content_height + geometry.margin,
        node_width=geometry.node_width,
        node_height=geometry.node_height,
        hidden_dependencies=len(dependencies) - len(shown),
    )


def _upstream_boxes(
    chain: DependencyChain, row_y: float, target_x: float, step: float
) -> list[NodeBox]:
    """Chain nodes from the root to just before the target, right-aligned to it."""
    upstream = chain.packages[:-1]
    count = len(upstream)
    return [
        NodeBox(name, NodeRole.UPSTREAM, target_x - (count - position) * step, row_y)
        for position, name in enumerate(upstream)
    ]
