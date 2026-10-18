"""Compatibility entry point: materials episodes now use the agent environment.

Reports are written to reports/agent-environment/. Historical pre-interface
reports remain in reports/materials-episode/ for traceability.
"""
from run_agent_episode import main

if __name__=='__main__':main()
