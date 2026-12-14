"""Read-only mission suggestion boundary. Caller owns mission state and policy."""
def summarize_mission(context, *, model, gateway, authorize):
    if not callable(authorize) or authorize("vela", "ai.mission_summary") is not True:
        raise PermissionError("Mission capability not approved")
    if not isinstance(context, str) or not 1 <= len(context) <= 16000:
        raise ValueError("Invalid mission context")
    response = gateway("lemonade", model, [{"role":"user","content":context}])
    if response.get("execution") != "none" or not isinstance(response.get("content"), str):
        raise ValueError("Unexpected AI response")
    return {"draft_summary":response["content"],"mission_changed":False,"execution":"none"}
