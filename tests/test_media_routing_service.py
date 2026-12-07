from src.media_routing_service import MediaWorkload, choose_media_route


def test_workload_keeps_the_selected_provider_out() -> None:
    workload = MediaWorkload("asset-1", "transcode-1", "creator-1")
    decision = choose_media_route(workload, "incumbent-video")
    assert decision.capability == "ai.chat"
    assert decision.excluded_provider == "incumbent-video"
    assert decision.workload.processing_job == "transcode-1"
