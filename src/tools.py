def mock_lead_capture(name: str, email: str, platform: str):
    """Mock API function to capture leads."""
    print(f"Lead captured successfully: {name}, {email}, {platform}")
    return {"status": "success", "message": "Lead captured successfully."}
