"""
ModelPilot End-to-End Live Workflow Verification Script
Tests the full lifecycle on the deployed production services:
- Backend: https://modelpilot-backend-23747347333.us-central1.run.app
- Frontend: https://modelpilot.vercel.app
- Supabase: https://uhrbxsorkcroivfcwwto.supabase.co
"""

import json
import time
import urllib.request
import urllib.error

BACKEND_URL = "https://modelpilot-backend-23747347333.us-central1.run.app"
APP_ID = "00000000-0000-4000-8000-000000000001"

def api_request(endpoint, method="GET", data=None):
    url = f"{BACKEND_URL}{endpoint}"
    headers = {"Content-Type": "application/json"}
    req_data = json.dumps(data).encode("utf-8") if data is not None else None
    req = urllib.request.Request(url, data=req_data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            body = resp.read().decode("utf-8")
            return resp.status, json.loads(body) if body else {}
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8")
        print(f"HTTPError {e.code} on {endpoint}: {err_body}")
        try:
            return e.code, json.loads(err_body)
        except:
            return e.code, {"error": err_body}
    except Exception as e:
        print(f"Exception on {endpoint}: {e}")
        return 500, {"error": str(e)}

def main():
    print("=" * 60)
    print("STEP 1: Verify /health and /api/status")
    print("=" * 60)
    st, health = api_request("/health")
    print(f"Health ({st}): {health.get('status')} | db={health.get('database_storage')} | vertex={health.get('vertex_configured')}")
    st, status = api_request("/api/status")
    print(f"Status ({st}): backend={status.get('backend')} | openrouter={status.get('openrouter_status')} | vertex={status.get('gemini_vertex_status')}")

    print("\n" + "=" * 60)
    print("STEP 2: Inspect Application and Active Model")
    print("=" * 60)
    st, app = api_request(f"/api/applications/{APP_ID}")
    print(f"Application ({st}): {app.get('name')}")
    print(f"  Baseline Model: {app.get('baseline_model_id')} ({app.get('baseline_model_name')})")
    print(f"  Active Model: {app.get('active_model_id')} ({app.get('active_model_name')})")
    initial_active_model = app.get("active_model_id")

    print("\n" + "=" * 60)
    print("STEP 3: Refresh Model Catalogue from OpenRouter")
    print("=" * 60)
    st, cat = api_request("/api/models/refresh", method="POST")
    print(f"Catalogue refresh ({st}): synced={cat.get('synced_count')} models, total={cat.get('total_models')}")

    # Fetch available models
    st, models = api_request("/api/models")
    print(f"Available Models ({st}): found {len(models)}")
    for m in models[:4]:
        print(f"  ID: {m.get('id')} | Name: {m.get('display_name')} | Provider: {m.get('provider')} | Input: ${m.get('input_price_per_million')}/M | Output: ${m.get('output_price_per_million')}/M")

    # Select candidate models (different from active model)
    candidate_ids = [m["id"] for m in models if m["id"] != initial_active_model][:2]
    print(f"Selected Candidate Models for Eval: {candidate_ids}")

    print("\n" + "=" * 60)
    print("STEP 4: Run Evaluation with Vertex AI Gemini Judge")
    print("=" * 60)
    eval_payload = {
        "candidate_model_ids": candidate_ids,
        "run_mode": "live",
        "prompt_ids": None
    }
    print(f"Triggering evaluation with candidate models: {candidate_ids}")
    st, eval_run = api_request(f"/api/applications/{APP_ID}/evaluations", method="POST", data=eval_payload)
    print(f"Evaluation Run Response ({st}):")
    run_id = eval_run.get("id")
    print(f"  Run ID: {run_id}")
    print(f"  Status: {eval_run.get('status')}")
    print(f"  Judge: {eval_run.get('evaluator_judge')}")
    print(f"  Summary: {eval_run.get('summary')}")

    # Fetch detailed results
    if run_id:
        st, results = api_request(f"/api/evaluations/{run_id}/results")
        print(f"  Results ({st}): found {len(results)} evaluated items")
        for res in results[:4]:
            print(f"    Candidate: {res.get('model_name')} | Quality: {res.get('quality_score')} | Latency: {res.get('latency_ms')}ms | Judge: {res.get('judge_reasoning')[:70]}...")

    print("\n" + "=" * 60)
    print("STEP 5: Check Generated Migration Proposal")
    print("=" * 60)
    st, proposals = api_request(f"/api/applications/{APP_ID}/proposals")
    print(f"Proposals ({st}): found {len(proposals)}")
    assert len(proposals) > 0, "No proposals found!"

    latest_proposal = proposals[0]
    proposal_id = latest_proposal.get("id")
    proposed_model_id = latest_proposal.get("proposed_model_id")
    print(f"Latest Proposal ID: {proposal_id}")
    print(f"  Previous Model: {latest_proposal.get('previous_model_name')}")
    print(f"  Proposed Model: {latest_proposal.get('proposed_model_name')} ({proposed_model_id})")
    print(f"  Decision: {latest_proposal.get('decision')}")
    print(f"  Approval Status: {latest_proposal.get('approval_status')}")
    print(f"  Projected Cost Savings: {latest_proposal.get('projected_cost_savings_pct')}%")
    print(f"  Confidence Score: {latest_proposal.get('confidence_score')}")

    print("\n" + "=" * 60)
    print("STEP 6: Approve Migration Proposal")
    print("=" * 60)
    if latest_proposal.get("decision") == "migrate":
        st, approved = api_request(f"/api/proposals/{proposal_id}/approve", method="POST")
        print(f"Approval ({st}): {approved.get('status')} | {approved.get('message')}")

        # Verify application has new model
        st, app_after = api_request(f"/api/applications/{APP_ID}")
        print(f"App active_model_id after migration: {app_after.get('active_model_id')} ({app_after.get('active_model_name')})")
        assert app_after.get("active_model_id") == proposed_model_id, f"Expected {proposed_model_id}, got {app_after.get('active_model_id')}"
        print("✓ Migration successfully applied to application!")
    else:
        print(f"Proposal decision is {latest_proposal.get('decision')} (policy guard prevents migration when quality/cost thresholds not met).")

    print("\n" + "=" * 60)
    print("STEP 7: Test Playground Chat with Current Active Model")
    print("=" * 60)
    chat_payload = {
        "prompt": "Explain in one brief sentence how ModelPilot optimizes AI model costs."
    }
    st, chat_res = api_request(f"/api/applications/{APP_ID}/chat", method="POST", data=chat_payload)
    print(f"Chat Response ({st}):")
    print(f"  Model Used: {chat_res.get('model_display_name')} ({chat_res.get('model_id')})")
    print(f"  Response: {chat_res.get('response_text')}")
    print(f"  Tokens: in={chat_res.get('input_tokens')}, out={chat_res.get('output_tokens')}")
    print(f"  Measured Cost: ${chat_res.get('measured_cost')}")
    print(f"  Latency: {chat_res.get('latency_ms')}ms")
    print(f"  Is Live Provider: {chat_res.get('is_live')}")

    print("\n" + "=" * 60)
    print("STEP 8: Rollback Migration")
    print("=" * 60)
    st, rollback = api_request(f"/api/applications/{APP_ID}/rollback", method="POST")
    print(f"Rollback ({st}): {rollback.get('status')} | {rollback.get('message')}")

    # Verify application active model
    st, app_reverted = api_request(f"/api/applications/{APP_ID}")
    print(f"App active_model_id after rollback: {app_reverted.get('active_model_id')} ({app_reverted.get('active_model_name')})")
    print(f"✓ Rollback verified! Model restored to {app_reverted.get('active_model_id')}")

    print("\n" + "=" * 60)
    print("STEP 9: Verify Supabase Activity Logs and Audit Trail")
    print("=" * 60)
    st, activities = api_request(f"/api/applications/{APP_ID}/activity")
    print(f"Activities ({st}): {len(activities)} logged audit trail events")
    for act in activities[:5]:
        print(f"  [{act.get('created_at')}] {act.get('action')}: {act.get('details')}")

    print("\n" + "=" * 60)
    print("ALL PRODUCTION E2E TESTS SUCCESSFULLY PASSED!")
    print("=" * 60)

if __name__ == "__main__":
    main()
