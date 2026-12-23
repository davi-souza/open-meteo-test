---
title: "Weather API partial failures"
description: "How the HTTP weather endpoint reports city lookup failures while retaining successful results."
---

The weather endpoint returns HTTP 200 for both partial and complete city lookup failures. Its response includes successful records and an error for each failed city, so clients must inspect the errors array even when the HTTP request succeeds. Invalid request parameters return HTTP 422.
