import asyncio
import httpx
from app.main import app

async def main():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        print("=== MODELPILOT END-TO-END DEMO WORKFLOW ===")
        
        # 1. Health & Status
        r = await client.get("/health")
        print(f"1. Health check: {r.status_code} -> {r.json()}")
        
        status_r = await client.get("/api/status")
        print(f"2. System status: {status_r.status_code} -> {status_r.json()}")
        
        # 2. Get Application
        apps_r = await client.get("/api/applications")
        apps = apps_r.json()
        app_data = apps[0]
        app_id = app_data["id"]
        print(f"3. Target Application: '{app_data['name']}' (ID: {app_id})")
        print(f"   Baseline Model: {app_data['baseline_model_id']}")
        print(f"   Active Model: {app_data['active_model_id']}")
        
        # 3. Watcher Model Sync
        sync_r = await client.post(f"/api/models/refresh?application_id={app_id}")
        print(f"4. Watcher sync result: {sync_r.status_code} -> {sync_r.json()}")
        
        # 4. Trigger Quick Evaluation Run
        print("5. Triggering Google ADK Evaluation Run (Baseline vs Gemini 2.5 Flash)...")
        eval_payload = {
            "candidate_model_ids": ["22222222-0002-4000-8000-000000000002"],
            "run_mode": "quick"
        }
        eval_r = await client.post(f"/api/applications/{app_id}/evaluations", json=eval_payload)
        eval_data = eval_r.json()
        run_id = eval_data["run_id"]
        print(f"   Evaluation Run Created: {run_id}")
        print(f"   Status: {eval_data['status']}")
        print(f"   Proposals Generated: {len(eval_data.get('proposals', []))}")
        
        # 5. Fetch Evaluation Results
        results_r = await client.get(f"/api/evaluations/{run_id}/results")
        results = results_r.json()
        print(f"6. Results evaluated: {len(results)} prompt responses scored")
        for res in results[:2]:
            print(f"   - Model: {res['model_id']} | Score: {res.get('quality_score')} | Latency: {res.get('latency_ms')}ms")
            
        # 6. Fetch Proposals
        proposals_r = await client.get(f"/api/applications/{app_id}/proposals")
        proposals = proposals_r.json()
        pending_props = [p for p in proposals if p["approval_status"] == "pending"]
        print(f"7. Pending Migration Proposals: {len(pending_props)}")
        if not pending_props:
            raise RuntimeError("No pending proposal generated!")
            
        target_proposal = pending_props[0]
        print(f"   Proposal ID: {target_proposal['id']}")
        print(f"   Proposed: {target_proposal['proposed_model_id']}")
        print(f"   Decision: {target_proposal['decision']}")
        print(f"   Baseline Quality: {target_proposal['baseline_quality']} -> Candidate Quality: {target_proposal['candidate_quality']}")
        print(f"   Est. Monthly Savings: ${target_proposal.get('estimated_monthly_savings', 0):.2f}")
        print(f"   Reason: {target_proposal['decision_reason']}")
        
        # 7. Approve Migration
        print(f"8. Approving Proposal {target_proposal['id']}...")
        approve_r = await client.post(f"/api/proposals/{target_proposal['id']}/approve")
        print(f"   Approve response: {approve_r.status_code} -> {approve_r.json()}")
        
        # 8. Verify Active Model Updated in Database
        app_after_r = await client.get(f"/api/applications/{app_id}")
        app_after = app_after_r.json()
        print(f"9. Application Active Model after approval: {app_after['active_model_id']}")
        assert app_after["active_model_id"] == target_proposal["proposed_model_id"], "Active model was not updated!"
        
        # 9. Test Playground with New Active Model
        print("10. Testing Playground chat with newly migrated active model...")
        chat_r = await client.post(f"/api/applications/{app_id}/chat", json={
            "prompt": "Create a modern hero section for an AI landing page"
        })
        chat_data = chat_r.json()
        print(f"   Playground returned from: {chat_data['model_id']}")
        print(f"   Latency: {chat_data['latency_ms']}ms | Tokens: {chat_data.get('input_tokens')}+{chat_data.get('output_tokens')}")
        print(f"   Snippet: {chat_data['response_text'][:120]}...")
        assert chat_data["model_id"] == target_proposal["proposed_model_id"], "Playground did not invoke new active model!"
        
        # 10. Execute Rollback
        print("11. Executing 1-Click Rollback to Baseline...")
        rollback_r = await client.post(f"/api/applications/{app_id}/rollback")
        print(f"   Rollback response: {rollback_r.status_code} -> {rollback_r.json()}")
        
        # 11. Verify Rollback Restored Baseline
        app_rolled_r = await client.get(f"/api/applications/{app_id}")
        app_rolled = app_rolled_r.json()
        print(f"12. Application Active Model after rollback: {app_rolled['active_model_id']}")
        assert app_rolled["active_model_id"] == app_data["baseline_model_id"], "Rollback did not restore baseline model!"
        
        # 12. Check Activity Log Audit Trail
        act_r = await client.get(f"/api/applications/{app_id}/activity")
        act_logs = act_r.json()
        print(f"13. Audit Trail Entries: {len(act_logs)}")
        for log in act_logs[:4]:
            print(f"    [{log['agent_name']}] ({log['event_type']}): {log['message']}")
            
        print("\n=======================================================")
        print("SUCCESS: COMPLETE 12-STAGE PIPELINE VERIFIED END-TO-END!")
        print("=======================================================")

if __name__ == "__main__":
    asyncio.run(main())
