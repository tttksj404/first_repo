"""MCP server (stdio) for Claude Code — thin wrapper over core.py."""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP
from core import (
    bot_overview, list_strategies, strategy_detail, strategy_state,
    recent_decisions, kill_switch_status, tail_log, runtime_summary,
    active_positions, strategy_backtest_runs,
)

mcp = FastMCP("quant-binance")

mcp.tool()(bot_overview)
mcp.tool()(list_strategies)
mcp.tool()(strategy_detail)
mcp.tool()(strategy_state)
mcp.tool()(recent_decisions)
mcp.tool()(kill_switch_status)
mcp.tool()(tail_log)
mcp.tool()(runtime_summary)
mcp.tool()(active_positions)
mcp.tool()(strategy_backtest_runs)

if __name__ == "__main__":
    mcp.run(transport="stdio")
