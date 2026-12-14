# OppsVlog MCP Server — Flat Deploy Package

All project files are in the repository root. There are no source subfolders.

## Included
- FastAPI dashboard and REST API
- Remote MCP endpoint at `/mcp` (Streamable HTTP)
- MCP tools: `create_video_plan`, `create_video_job`
- Basic 9:16 storyboard MP4 export with Pillow and FFmpeg

**Scope note:** This starter renders designed title-card/storyboard MP4s. It does not yet generate original AI video footage, voiceover, music, or full motion graphics. Add licensed media-generation APIs for those features.

## Deploy to Render
1. Create a GitHub repository.
2. Extract this ZIP and upload all files directly to the repository root.
3. In Render, select New > Blueprint and connect that repository.
4. Render reads `render.yaml` and installs dependencies.
5. Set `PUBLIC_BASE_URL` to your deployed HTTPS service URL in Render Environment settings.
6. Verify `https://YOUR-SERVICE.onrender.com/health`.
7. MCP URL: `https://YOUR-SERVICE.onrender.com/mcp`.

## Claude connection
Add a custom remote MCP connector in Claude using Streamable HTTP and the HTTPS `/mcp` URL. Availability and authorization flow depend on your Claude plan/workspace. This starter does not implement OAuth or per-user authentication; secure it before public production use.

## Local run
Requires Python 3.11+ and FFmpeg:
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```
Open http://127.0.0.1:8000.

## Production limitations
- In-memory jobs reset when the process restarts and are not shared across instances.
- Render local disk may be ephemeral; use object storage for persistent MP4s.
- Add authentication, rate limiting, durable queue/database, user isolation and strict CORS origins.
- Never commit API keys or secrets to GitHub.


## Render host security

The MCP Streamable HTTP transport explicitly allows the deployed Render host `mcp-oppsvblog.onrender.com` while keeping DNS-rebinding protection enabled. If the public hostname changes, update `allowed_hosts` and the matching HTTPS origin in `main.py`.

MCP endpoint: `https://mcp-oppsvblog.onrender.com/mcp`
Health endpoint: `https://mcp-oppsvblog.onrender.com/health`
