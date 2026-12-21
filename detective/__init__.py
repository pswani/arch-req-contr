"""Local review only. Turn off remote callbacks before LangChain imports."""

import os

for key in (
    "LANGCHAIN_TRACING",
    "LANGCHAIN_TRACING_V2",
    "LANGSMITH_TRACING",
    "LANGSMITH_TRACING_V2",
    "LANGSMITH_OTEL_ENABLED",
):
    os.environ[key] = "false"
