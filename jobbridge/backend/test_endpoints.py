"""
Comprehensive API endpoint testing script.
Tests jobs, applications, profiles, and verification endpoints.
"""
import json
import uuid
import urllib.request
import urllib.error
from urllib.parse import urlencode

API_BASE = "http://127.0.0.1:5000/api/v1"

def request(method, path, body=None, token=None):
    """Helper to make API requests."""
    url = f"{API_BASE}{path}"
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    
    data = json.dumps(body).encode() if body else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    
    try:
        resp = urllib.request.urlopen(req)
        return json.loads(resp.read().decode()), resp.status
    except urllib.error.HTTPError as e:
        return json.loads(e.read().decode()), e.code


# ═══════════════════════════════════════════════════════════════════════════
#  SETUP: Register & login as EMPLOYEE
# ═══════════════════════════════════════════════════════════════════════════

email = f"testuser_{uuid.uuid4().hex[:8]}@example.com"
print(f"\n📝 SETUP: Registering employee: {email}")

reg_body = {
    "role": "employee",
    "email": email,
    "password": "TestPass123!",
    "full_name": "Test Employee"
}
reg_resp, status = request("POST", "/auth/register", reg_body)
print(f"   Status: {status}")
access_token = reg_resp["data"]["access_token"]
user_id = reg_resp["data"]["id"]
print(f"   ✓ Logged in as: {email} (ID: {user_id})")


# ═══════════════════════════════════════════════════════════════════════════
#  ALSO: Register & login as EMPLOYER for job posting
# ═══════════════════════════════════════════════════════════════════════════

employer_email = f"employer_{uuid.uuid4().hex[:8]}@example.com"
print(f"\n📝 SETUP: Registering employer: {employer_email}")

employer_reg = {
    "role": "employer",
    "email": employer_email,
    "password": "TestPass123!",
    "company_name": "Test Company"
}
emp_resp, status = request("POST", "/auth/register", employer_reg)
print(f"   Status: {status}")
employer_token = emp_resp["data"]["access_token"]
employer_id = emp_resp["data"]["id"]
print(f"   ✓ Logged in as: {employer_email} (ID: {employer_id})")


# ═══════════════════════════════════════════════════════════════════════════
#  1. JOBS ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════════

print("\n" + "="*70)
print("1️⃣  JOBS ENDPOINTS")
print("="*70)

# 1a. List jobs (no auth required)
print("\n[1a] GET /jobs - List all jobs (public)")
jobs_list, status = request("GET", "/jobs")
print(f"    Status: {status}")
print(f"    Jobs found: {len(jobs_list['data']['items'])}")
initial_job_count = len(jobs_list['data']['items'])

# 1b. Create a job (as employer)
print("\n[1b] POST /jobs - Employer creates a job")
job_body = {
    "title": "Senior Python Developer",
    "description": "We are looking for an experienced Python developer.",
    "requirements": "5+ years experience with Flask",
    "benefits": "Competitive salary, health insurance",
    "location": "Remote",
    "job_type": "full_time",
    "salary_min": 100000,
    "salary_max": 150000,
    "experience_level": "senior"
}
job_resp, status = request("POST", "/jobs", job_body, employer_token)
print(f"    Status: {status}")
if status == 201:
    job_id = job_resp["data"]["id"]
    print(f"    ✓ Job created: ID {job_id}")
else:
    print(f"    ✗ Error: {job_resp}")
    job_id = None

# 1c. Get single job
if job_id:
    print(f"\n[1c] GET /jobs/{{id}} - Retrieve job {job_id}")
    single_job, status = request("GET", f"/jobs/{job_id}")
    print(f"    Status: {status}")
    if status == 200:
        print(f"    ✓ Job title: {single_job['data']['title']}")
    else:
        print(f"    ✗ Error: {single_job}")

# 1d. List jobs again (should have one more)
print("\n[1d] GET /jobs - List jobs after creation")
jobs_list2, status = request("GET", "/jobs")
print(f"    Status: {status}")
print(f"    Jobs found: {len(jobs_list2['data']['items'])} (was {initial_job_count})")


# ═══════════════════════════════════════════════════════════════════════════
#  2. PROFILES ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════════

print("\n" + "="*70)
print("2️⃣  PROFILES ENDPOINTS")
print("="*70)

# 2a. Get employee profile
print("\n[2a] GET /profiles/employee/{{id}} - Get employee profile")
emp_profile, status = request("GET", f"/profiles/employee/{user_id}")
print(f"    Status: {status}")
if status == 200:
    print(f"    ✓ Name: {emp_profile['data']['full_name']}")
    print(f"    ✓ Title: {emp_profile['data']['title']}")
    print(f"    ✓ Skills: {emp_profile['data']['skills']}")
else:
    print(f"    ✗ Error: {emp_profile}")

# 2b. Update employee profile (as logged-in employee)
print("\n[2b] PUT /profiles/employee - Update employee profile")
update_profile = {
    "full_name": "Test Employee",
    "title": "Python Developer",
    "bio": "Passionate about building great software",
    "location": "San Francisco, CA",
    "phone": "+1-555-1234",
    "years_experience": 5,
    "availability": "immediately"
}
update_resp, status = request("PUT", "/profiles/employee", update_profile, access_token)
print(f"    Status: {status}")
if status == 200:
    print(f"    ✓ Profile updated")
else:
    print(f"    ✗ Error: {update_resp}")

# 2c. Get employer profile
print("\n[2c] GET /profiles/employer/{{id}} - Get employer profile")
emp_company, status = request("GET", f"/profiles/employer/{employer_id}", token=None)
print(f"    Status: {status}")
if status == 200:
    print(f"    ✓ Company: {emp_company['data']['company_name']}")
else:
    print(f"    ✗ Error: {emp_company}")

# 2d. Update employer profile
print("\n[2d] PUT /profiles/employer - Update employer profile")
update_employer = {
    "company_name": "Test Company",
    "industry": "Technology",
    "company_size": "11-50",
    "description": "A growing tech startup",
    "website": "https://testcompany.com",
    "location": "San Francisco, CA"
}
update_emp_resp, status = request("PUT", "/profiles/employer", update_employer, employer_token)
print(f"    Status: {status}")
if status == 200:
    print(f"    ✓ Employer profile updated")
else:
    print(f"    ✗ Error: {update_emp_resp}")


# ═══════════════════════════════════════════════════════════════════════════
#  3. APPLICATIONS ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════════

print("\n" + "="*70)
print("3️⃣  APPLICATIONS ENDPOINTS")
print("="*70)

if job_id:
    # 3a. Submit an application
    print(f"\n[3a] POST /applications - Employee applies to job {job_id}")
    app_body = {
        "job_id": job_id,
        "cover_letter": "I am very interested in this position. I have 5 years of Python experience."
    }
    app_resp, status = request("POST", "/applications", app_body, access_token)
    print(f"    Status: {status}")
    if status == 201:
        app_id = app_resp["data"]["id"]
        print(f"    ✓ Application submitted: ID {app_id}")
    else:
        print(f"    ✗ Error: {app_resp}")
        app_id = None

    # 3b. List employee's applications
    print("\n[3b] GET /applications/mine - List employee's applications")
    my_apps, status = request("GET", "/applications/mine", token=access_token)
    print(f"    Status: {status}")
    if status == 200:
        print(f"    ✓ Found {len(my_apps['data']['items'])} application(s)")
        for app in my_apps['data']['items']:
            print(f"      - Job: {app['job']['title']}, Status: {app['status']}")
    else:
        print(f"    ✗ Error: {my_apps}")

    # 3c. Get single application (as employer)
    if app_id:
        print(f"\n[3c] GET /applications/{{id}} - Get application {app_id}")
        single_app, status = request("GET", f"/applications/{app_id}", token=access_token)
        print(f"    Status: {status}")
        if status == 200:
            print(f"    ✓ Application status: {single_app['data']['status']}")
        else:
            print(f"    ✗ Error: {single_app}")

        # 3d. Employer views applications for their job
        print(f"\n[3d] GET /applications/job/{{jobId}} - Employer sees job applications")
        job_apps, status = request("GET", f"/applications/job/{job_id}", token=employer_token)
        print(f"    Status: {status}")
        if status == 200:
            print(f"    ✓ Found {len(job_apps['data']['items'])} application(s) for this job")
        else:
            print(f"    ✗ Error: {job_apps}")

        # 3e. Employer updates application status
        print(f"\n[3e] PUT /applications/{{id}}/status - Employer updates status")
        status_update = {"status": "shortlisted"}
        status_resp, http_status = request("PUT", f"/applications/{app_id}/status", status_update, employer_token)
        print(f"    Status: {http_status}")
        if http_status == 200:
            print(f"    ✓ Application status updated to: {status_resp['data']['status']}")
        else:
            print(f"    ✗ Error: {status_resp}")
else:
    print("\n    ⚠️  Skipped (no job created)")


# ═══════════════════════════════════════════════════════════════════════════
#  4. VERIFICATION ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════════

print("\n" + "="*70)
print("4️⃣  VERIFICATION ENDPOINTS")
print("="*70)

# 4a. Submit verification request
print("\n[4a] POST /verification/submit - Employee submits verification")
verify_body = {
    "document_type": "national_id",
    "document_url": "https://example.com/docs/id_photo.jpg"
}
verify_resp, status = request("POST", "/verification/submit", verify_body, access_token)
print(f"    Status: {status}")
if status == 201:
    verify_id = verify_resp["data"]["id"]
    print(f"    ✓ Verification request submitted: ID {verify_id}")
else:
    print(f"    ✗ Error: {verify_resp}")
    verify_id = None

# 4b. Get user's verification requests
print("\n[4b] GET /verification/my-requests - User views their requests")
my_verify, status = request("GET", "/verification/my-requests", token=access_token)
print(f"    Status: {status}")
if status == 200:
    print(f"    ✓ Found {len(my_verify['data'])} verification request(s)")
    for req in my_verify['data']:
        print(f"      - Type: {req['document_type']}, Status: {req['status']}")
else:
    print(f"    ✗ Error: {my_verify}")

# 4c. List all verification requests (admin view)
print("\n[4c] GET /verification/requests - List all requests (admin only)")
all_verify, status = request("GET", "/verification/requests", token=None)
print(f"    Status: {status}")
if status == 200:
    print(f"    ✓ Found {len(all_verify['data']['items'])} total request(s)")
else:
    print(f"    ✗ Error: {all_verify}")


# ═══════════════════════════════════════════════════════════════════════════
#  SUMMARY
# ═══════════════════════════════════════════════════════════════════════════

print("\n" + "="*70)
print("✅ TEST COMPLETE")
print("="*70)
print("\nEndpoints tested:")
print("  - Jobs: list, create, get")
print("  - Profiles: get employee, update employee, get employer, update employer")
print("  - Applications: submit, list (user), list (job), get, update status")
print("  - Verification: submit, my requests, all requests")
