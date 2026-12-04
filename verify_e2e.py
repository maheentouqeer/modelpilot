import sys
import os
import json
import httpx

# Add backend directory to sys.path so app can be imported if needed
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:8000")

def get_client():
    # Try connecting to live server first; fall back to TestClient for isolated test environments
    try:
        c = httpx.Client(base_url=BASE_URL, timeout=60.0)
        r = c.get("/health")
        if r.status_code == 200:
            return c, f"Live HTTP Server ({BASE_URL})"
        c.close()
    except Exception:
        pass
    
    from fastapi.testclient import TestClient
    from app.main import app
    c = TestClient(app)
    return c, "In-Process TestClient"

def run_workflow_test():
    client, transport_type = get_client()
    print(f"=== ModelPilot Live End-to-End Workflow Verification ===")
    print(f"Transport: {transport_type}\n")
    
    try:
        # Step 1: Health & API status
        print("[Step 1] Checking /health and /api/status...")
        r = client.get("/health")
        assert r.status_code == 200, f"Health check failed: {r.text}"
        health = r.json()
        print(f"  Health: {health['status']} | Demo Mode: {health['demo_mode']} | ADK: {health['adk_configured']}")

        r = client.get("/api/status")
        assert r.status_code == 200, f"Status check failed: {r.text}"
        status = r.json()
        print(f"  API Status: Backend {status['backend']}, DB: {status['database']}\n")

        # Step 2: Fetch applications
        print("[Step 2] Fetching applications...")
        r = client.get("/api/applications")
        assert r.status_code == 200, f"Get applications failed: {r.text}"
        apps = r.json()
        assert len(apps) > 0, "No applications found"
        app = apps[0]
        app_id = app["id"]
        baseline_id = app["baseline_model_id"]
        initial_active_id = app["active_model_id"]
        print(f"  Application: '{app['name']}' (ID: {app_id})")
        print(f"  Baseline Model: {app['baseline_model_name']} ({baseline_id})")
        print(f"  Active Model: {app['active_model_name']} ({initial_active_id})\n")

        # Step 3: Refresh model catalogue (Watcher Agent)
        print("[Step 3] Refreshing model catalogue (Watcher Agent)...")
        r = client.post("/api/models/refresh")
        assert r.status_code == 200, f"Catalogue refresh failed: {r.text}"
        refresh_res = r.json()
        print(f"  Watcher Result: {refresh_res.get('message')} | Live Feed: {refresh_res.get('is_live')} | Updated: {refresh_res.get('updated_count', 0)}\n")

        # Step 4: Verify models catalogue
        print("[Step 4] Checking models catalogue...")
        r = client.get("/api/models")
        assert r.status_code == 200
        models = r.json()
        print(f"  Available Models: {len(models)}")
        for m in models:
            print(f"   - {m['display_name']} | Input: ${m['input_price_per_million']}/M | Output: ${m['output_price_per_million']}/M")
        
        # Select candidate: Google Gemini 2.5 Flash
        candidate_id = "22222222-0002-4000-8000-000000000002"
        candidate_model = next((m for m in models if m["id"] == candidate_id), None)
        assert candidate_model is not None, "Candidate model not found in catalogue"
        print(f"\n  Selected Candidate: {candidate_model['display_name']} (ID: {candidate_id})\n")

        # Step 5: Trigger Evaluation Workflow (Google ADK Supervisor + Evaluator + Decision Agent)
        print("[Step 5] Triggering Evaluation Run (Supervisor + Evaluator + Decision Agents)...")
        eval_payload = {
            "candidate_model_ids": [candidate_id],
            "run_mode": "quick"
        }
        r = client.post(f"/api/applications/{app_id}/evaluations", json=eval_payload)
        assert r.status_code == 200, f"Evaluation failed: {r.text}"
        eval_res = r.json()
        run_id = eval_res["run_id"]
        print(f"  Evaluation Run ID: {run_id} | Status: {eval_res['status']}")
        print(f"  Generated Proposals: {len(eval_res['proposals'])}\n")

        # Step 6: Verify Evaluation Run details & Results
        print("[Step 6] Inspecting evaluation run details and prompt-level results...")
        r = client.get(f"/api/evaluations/{run_id}")
        assert r.status_code == 200
        run_details = r.json()
        print(f"  Run Status: {run_details['status']}")
        print(f"  Supervisor Summary: {run_details['supervisor_summary']}")

        r = client.get(f"/api/evaluations/{run_id}/results")
        assert r.status_code == 200
        results = r.json()
        print(f"  Prompt-level results logged: {len(results)}")
        for res in results[:2]:
            print(f"   - Prompt: '{res['prompt_title']}' | Model: {res['model_name']} | Score: {res['quality_score']}/100 | Cost: ${res['measured_cost']:.6f}")
        print()

        # Step 7: Inspect Migration Proposal
        print("[Step 7] Inspecting migration proposal...")
        r = client.get(f"/api/applications/{app_id}/proposals")
        assert r.status_code == 200
        proposals = r.json()
        assert len(proposals) > 0, "No proposals found"
        latest_proposal = proposals[0]
        prop_id = latest_proposal["id"]
        print(f"  Proposal ID: {prop_id}")
        print(f"  Baseline Quality: {latest_proposal['baseline_quality']}/100")
        print(f"  Candidate Quality: {latest_proposal['candidate_quality']}/100 (Delta: {latest_proposal['quality_delta']:+0.1f})")
        print(f"  Estimated Monthly Savings: ${latest_proposal['estimated_monthly_savings']:,.2f}")
        print(f"  Deterministic Decision: {latest_proposal['decision']}")
        print(f"  Reason: {latest_proposal['decision_reason']}")
        print(f"  Approval Status: {latest_proposal['approval_status']}\n")

        # Step 8: Approve Migration
        print("[Step 8] Approving Migration Proposal...")
        r = client.post(f"/api/proposals/{prop_id}/approve")
        assert r.status_code == 200, f"Approval failed: {r.text}"
        approval_res = r.json()
        print(f"  Approval Result: {approval_res['status']}")
        print(f"  New Active Model ID: {approval_res['active_model_id']}")

        # Verify application active model changed
        r = client.get(f"/api/applications/{app_id}")
        assert r.status_code == 200
        app_after_migration = r.json()
        assert app_after_migration["active_model_id"] == candidate_id, "Active model did not change to candidate"
        print(f"  Application Active Model is now: {app_after_migration['active_model_name']}\n")

        # Step 9: Test Playground with new active model
        print("[Step 9] Testing Playground chat with migrated model...")
        chat_payload = {
            "prompt": "Create a modern navigation bar schema with responsive mobile menu"
        }
        r = client.post(f"/api/applications/{app_id}/chat", json=chat_payload)
        assert r.status_code == 200, f"Chat failed: {r.text}"
        chat_res = r.json()
        print(f"  Chat responded via Model: {chat_res['model_display_name']} ({chat_res['model_id']})")
        print(f"  Inference Tokens: {chat_res['input_tokens']} in, {chat_res['output_tokens']} out | Cost: ${chat_res['measured_cost']:.6f} | Latency: {chat_res['latency_ms']}ms")
        print(f"  Response preview: {chat_res['response_text'][:120]}...\n")
        assert chat_res["model_id"] == candidate_id, "Playground did not route to the migrated model"

        # Step 10: Instantaneous Rollback
        print("[Step 10] Executing Instantaneous Rollback...")
        r = client.post(f"/api/applications/{app_id}/rollback")
        assert r.status_code == 200, f"Rollback failed: {r.text}"
        rollback_res = r.json()
        print(f"  Rollback Status: {rollback_res['status']}")
        print(f"  Message: {rollback_res['message']}")
        print(f"  Active Model restored to: {rollback_res['active_model_id']}")

        # Verify application active model restored to baseline
        r = client.get(f"/api/applications/{app_id}")
        assert r.status_code == 200
        app_after_rollback = r.json()
        assert app_after_rollback["active_model_id"] == baseline_id, "Active model did not roll back to baseline"
        print(f"  Application Active Model is now: {app_after_rollback['active_model_name']} ({app_after_rollback['active_model_id']})\n")

        # Step 11: Verify Activity Log Audit Trail
        print("[Step 11] Checking Activity Log audit trail...")
        r = client.get(f"/api/applications/{app_id}/activity")
        assert r.status_code == 200
        logs = r.json()
        print(f"  Total logged events: {len(logs)}")
        for entry in logs[:5]:
            print(f"   [{entry['created_at'][:19]}] [{entry['agent_name']}] {entry['event_type']}: {entry['message']}")
        print()

    finally:
        client.close()

    print("=== All 11 Steps of the End-to-End Workflow Passed Successfully! ===")

if __name__ == "__main__":
    run_workflow_test()
