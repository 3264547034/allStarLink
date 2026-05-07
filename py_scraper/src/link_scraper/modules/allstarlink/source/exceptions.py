"""AllStarLink 数据源异常定义。"""


class NodeNotFoundException(Exception):
    """节点不存在异常（HTTP 404）。

    当 API 返回 404 状态码时抛出，表示节点已不存在或从未存在。
    此类异常不应重试，应直接丢弃节点。
    """

    def __init__(self, node_id: int):
        self.node_id = node_id
        super().__init__(f"Node {node_id} not found (HTTP 404)")


class NodeForbiddenException(Exception):
    """节点访问被禁止异常（HTTP 403）。

    当 API 返回 403 状态码时抛出，表示节点访问被禁止。
    此类异常不应重试，应直接丢弃节点。
    """

    def __init__(self, node_id: int):
        self.node_id = node_id
        super().__init__(f"Node {node_id} access forbidden (HTTP 403)")


class RateLimitException(Exception):
    """速率限制异常（HTTP 429）。

    当 API 返回 429 状态码时抛出，表示触发速率限制。
    此类异常应在 Client 内部处理重试，不应向上抛出。
    """

    def __init__(self, node_id: int, retry_after: int):
        self.node_id = node_id
        self.retry_after = retry_after
        super().__init__(f"Rate limited for node {node_id}, retry after {retry_after}s")
