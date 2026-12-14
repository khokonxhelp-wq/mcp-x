from mcp.server.fastmcp import FastMCP

mcp = FastMCP(
    "OppsVlog",
    instructions=(
        "Help users develop video concepts and production-ready plans. "
        "Use create_video_plan for creative direction. Use create_video_job "
        "to render a basic storyboard MP4."
    ),
    stateless_http=True,
    json_response=True,
)

@mcp.tool()
def create_video_plan(
    idea: str,
    audience: str = "General audience",
    platform: str = "YouTube Shorts",
    style: str = "cinematic",
    language: str = "Bengali",
) -> dict:
    """Create a structured video theme, scene outline, graphics, design and color-grade plan."""
    clean_idea = idea.strip()
    if len(clean_idea) < 5:
        return {"error": "Please provide a more detailed video idea."}
    return {
        "title": clean_idea[:70],
        "theme": f"{style.title()} storytelling about: {clean_idea}",
        "audience": audience,
        "platform": platform,
        "language": language,
        "format": "9:16 vertical",
        "visual_direction": {
            "graphics": ["bold opening title", "scene labels", "subtle motion-style panels"],
            "design": "high-contrast typography, clean composition, readable safe margins",
            "color_grade": "deep shadows, balanced highlights, cinematic contrast",
            "style": style
        },
        "scene_outline": [
            {"scene": 1, "purpose": "Hook", "duration": "0-3s", "visual": "Strong title card"},
            {"scene": 2, "purpose": "Context", "duration": "3-10s", "visual": "Main idea and supporting points"},
            {"scene": 3, "purpose": "Payoff", "duration": "10-24s", "visual": "Key takeaway or reveal"},
            {"scene": 4, "purpose": "Close", "duration": "Final seconds", "visual": "Memorable closing card"}
        ],
        "production_note": (
            "This tool returns a creative plan, not AI-generated footage. "
            "Connect media-generation providers for generated scenes, narration and music."
        )
    }

@mcp.tool()
async def create_video_job(
    idea: str,
    duration_seconds: int = 30,
    style: str = "cinematic",
    language: str = "Bengali",
) -> dict:
    """Queue a basic MP4 storyboard render and return its job ID and status URL."""
    from main import VideoRequest, make_job, process_job
    import asyncio
    payload = VideoRequest(
        idea=idea, duration_seconds=duration_seconds,
        style=style, language=language
    )
    job_id = make_job(payload)
    asyncio.create_task(process_job(job_id))
    return {
        "job_id": job_id,
        "status": "queued",
        "status_endpoint": f"/api/video/jobs/{job_id}",
        "message": "A basic storyboard MP4 is being rendered. Check the status endpoint."
    }
