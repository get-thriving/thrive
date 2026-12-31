"""The text an MCP tool or resource gives for a failed Web API call."""


def describe_webapi_error(status_code: int, parsed: object, content: bytes) -> str:
    """The Web API error, as the text a ``ToolError`` or ``ResourceError`` carries.

    Every unsuccessful Web API response is this one case. The status, reason,
    and detail are what the model gets; there is no per-exception translation.
    """
    reason = getattr(parsed, "reason", None)
    if reason is not None and not isinstance(reason, str):
        reason = str(reason)
    raw_detail = getattr(parsed, "detail", None)
    if raw_detail is None:
        detail = content.decode("utf-8", errors="replace")[:500]
    elif isinstance(raw_detail, str):
        detail = raw_detail
    else:
        detail = "; ".join(
            f"{'.'.join(str(part) for part in item.loc)}: {item.msg}"
            for item in raw_detail
        )
    if reason:
        return f"{status_code}: {reason}: {detail}"
    return f"{status_code}: {detail}"
