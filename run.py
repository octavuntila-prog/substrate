"""
SUBSTRATE v2 — Entry Point
"""
import os
import sys
import uvicorn


def main():
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))
    reload = os.environ.get("RELOAD", "false").lower() == "true"

    print(f"""
    ╔═══════════════════════════════════════╗
    ║         SUBSTRATE v2                  ║
    ║     A Living Digital Ecosystem        ║
    ╚═══════════════════════════════════════╝
    
    Server: {host}:{port}
    Tick interval: {os.environ.get('TICK_INTERVAL', '2.0')}s
    Pulse every: {os.environ.get('PULSE_EVERY', '30')} ticks
    Database: {'connected' if os.environ.get('DATABASE_URL') else 'JSON only'}
    Voice: {'enabled' if os.environ.get('ANTHROPIC_API_KEY') else 'disabled'}
    """)

    uvicorn.run(
        "api.routes:app",
        host=host,
        port=port,
        reload=reload,
        log_level="info",
    )


if __name__ == "__main__":
    main()
