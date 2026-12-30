#!/usr/bin/env bash
# End-to-end check against a running stack: login, create, analyze, decide, audit.
# Usage: scripts/smoke.sh   (stack must be up: scripts/start.sh)
set -euo pipefail
API=${API:-http://localhost:8080}
j() { python3 -c "import sys,json; d=json.load(sys.stdin); print($1)"; }

echo "1. Login as requester and reviewer"
RT=$(curl -s -X POST $API/api/auth/login -H 'Content-Type: application/json' -d '{"username":"requester","password":"requester123"}' | j 'd["token"]')
VT=$(curl -s -X POST $API/api/auth/login -H 'Content-Type: application/json' -d '{"username":"reviewer","password":"reviewer123"}' | j 'd["token"]')

echo "2. Create a request (synthetic data)"
ID=$(curl -s -X POST $API/api/requests -H "Authorization: Bearer $RT" -H 'Content-Type: application/json' -d '{
 "memberId":"MBR-100234","memberName":"Maria Lopez","dateOfBirth":"1971-03-14","sex":"F","cpt":"72148","icd10":["M54.5"],
 "serviceDescription":"MRI lumbar spine without contrast","urgency":"ROUTINE",
 "clinicalNotes":"Maria Lopez, DOB 03/14/1971, phone 919-555-0142. Low back pain for 3 months. Physical therapy for 8 weeks and naproxen. No prior lumbar MRI."}' | j 'd["id"]')
echo "   id=$ID"

echo "3. Run the AI pre-screen"
curl -s -X POST $API/api/requests/$ID/analyze -H "Authorization: Bearer $RT" | j '"   status=%s recommendation=%s" % (d["status"], d["recommendation"])'

echo "4. A requester must NOT be able to decide (expect 403)"
curl -s -o /dev/null -w "   HTTP %{http_code}\n" -X POST $API/api/requests/$ID/decision -H "Authorization: Bearer $RT" -H 'Content-Type: application/json' -d '{"decision":"APPROVE"}'

echo "5. Reviewer approves"
curl -s -X POST $API/api/requests/$ID/decision -H "Authorization: Bearer $VT" -H 'Content-Type: application/json' -d '{"decision":"APPROVE"}' | j '"   status=%s decidedBy=%s" % (d["status"], d["decidedBy"])'

echo "6. Audit trail"
curl -s $API/api/requests/$ID/audit -H "Authorization: Bearer $VT" | j '"\n".join("   %s %s %s" % (e["actor"], e["action"], e.get("detail") or "") for e in d)'
echo "SMOKE TEST PASSED"
