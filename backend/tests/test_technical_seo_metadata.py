from app.services.seo_audit_service import technical_findings


def test_technical_metadata_never_invents_google_index_status():
    missing = technical_findings({}, "https://example.com")
    assert all(finding["status"] == "unknown" for finding in missing.values())
    result = technical_findings(
        {
            "yoast_head_json": {
                "robots": {"index": "noindex"},
                "canonical": "https://example.com/home",
            }
        },
        "https://example.com",
    )
    assert result["indexability_directive"]["status"] == "fail"
    assert result["canonical_metadata"]["status"] == "pass"
    assert result["google_index_status"]["status"] == "unknown"
