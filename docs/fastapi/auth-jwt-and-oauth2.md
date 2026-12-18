---
title: Authentication — JWT, API Keys & OAuth2
description: Password hashing, API-key constant-time checks, JWT access/refresh flow, and multi-tenant auth boundaries in FastAPI.
tags: [fastapi, security]
status: evergreen
difficulty: intermediate
---

# 🔐 FastAPI Auth — JWT, API Keys & Tenant Security

## 1. Problem Pehle
Agar AI backend public hai aur bina strong auth ke LLM proxy kar raha hai to koi bhi tumhara NVIDIA/OpenAI credit burn kar dega, ya ek tenant doosre tenant ke RAG docs padh lega.

## 2. Core Principles
- **API Keys (service-to-service):** Server-side `hmac.compare_digest` se check karo (timing attack prevention) aur DB me raw key ke bajaye SHA-256 hash store karo.
- **JWT (user sessions):** Signed token (`exp`, `sub`, `tenant_id`, `role`). Never trust unsigned/decoded payloads; verify signature + expiry on every request!
- **Password Hashing:** `bcrypt` / `argon2` — kabhi plain `SHA-256` password hash ke liye mat use karo (salted slow hash mandatory hai).

```mermaid
flowchart LR
    Req["Request + Bearer JWT / X-API-Key"] --> Auth["FastAPI Auth Dependency"]
    Auth -->|"Invalid / Expired"| E401["401 Unauthorized"]
    Auth -->|"Valid"| Ctx["AuthContext(tenant_id, role)"]
    Ctx --> RAG["Tenant-Filtered Query"]
```

## 3. Hands-on Code (API-Key + PyJWT Verification Pattern)

```python
import hmac
import jwt
from datetime import datetime, timedelta, timezone

SECRET = "dev-only-change-in-prod-32bytes-min"

def issue_jwt(user_id: str, tenant_id: str) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": user_id, "tenant_id": tenant_id, "exp": now + timedelta(minutes=30)}, SECRET, algorithm="HS256")

def verify_jwt(token: str) -> dict:
    return jwt.decode(token, SECRET, algorithms=["HS256"])

def verify_api_key(provided: str, expected: str) -> bool:
    return bool(provided) and hmac.compare_digest(provided, expected)

if __name__ == "__main__":
    tok = issue_jwt("u1", "acme")
    print("Decoded claims:", verify_jwt(tok))
```

## 4. Interview Q&A

**Q1. `==` string comparison ke bajaye `hmac.compare_digest` kyun use karte hain?**
*Answer:* Normal `==` pehle mismatched byte par turant return karta hai (timing side-channel leak); `compare_digest` constant time leta hai. Dono keys ko UTF-8 bytes encode karke `compare_digest` pass karo, aur invalid auth par generic `401` do without revealing key length or prefix hints.

**Q2. Multi-tenant RAG me `tenant_id` JWT/API key se hi kyun lena chahiye, request JSON body se kyun nahi?**
*Answer:* Request body user-controlled untrusted input hai — attacker apna `tenant_id` spoof karke doosre org ka data retrieve kar sakta hai. Defense in depth ke liye DB queries aur cache keys dono verified auth context se derive honi chahiye, jise cross-tenant isolation unit tests verify karein.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="FastAPI Auth Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "JWT payload ke andar sensitive database passwords ya raw API keys store kyun nahi karni chahiye?",
        "options": ["JWT base64url encoded hota hai (readable by anyone), encrypted nahi", "JWT 10 bytes se bada nahi ho sakta", "Browser JWT delete kar deta hai"],
        "answer": 0,
        "explain": "Standard JWS tokens signed hote hain (tamper-proof), lekin payload plain base64 decoded padha ja sakta hai."
      }
    ]
  }
  </script>
</div>

**Related:** [FastAPI Advanced](fastapi-advanced.md) · [AI Security](../production-ai/ai-security.md) · [Project 08 Capstone](../projects/08-ai-capstone.md)
