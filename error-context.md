# Error Context - Login Test Failure
## Page State
- **URL:** https://myapp.com/login
- **Title:** Login Page

## Elements Found on Page
| Selector | Visible | Enabled | Text |
| :--- | :--- | :--- | :--- |
| `[data-testid="user-input"]` | Yes | Yes | (empty) |
| `[data-testid="login-btn"]` | No | No | "Sign In" |
| `.error-message` | Yes | n/a | "Invalid Credentials" |

## Console Logs
- [Error] 401 Unauthorized - /api/v1/login