# PRD: Central Notification Module — 3-Mode WhatsApp & SMS Hub

**Objective:**  
Build a centralized **Notifications** module for **SPR Infra Homes ERP** that routes internal team and external buyer/vendor/contractor communications through **3 configurable delivery modes**:
1. **Message via SPR WhatsApp (with automatic fallback to SMS)** (`spr_whatsapp_with_sms_fallback`)
2. **Message via Portal User's WhatsApp** (`user_whatsapp` — default for all internal team communications via pre-filled `wa.me` deep-link)
3. **Message via SMS** (`sms`)

with Owner-managed per-event rules, a central delivery audit log (`notification_logs`), 1-click **Send / Share** controls on key ERP screens, and strict RBAC confidentiality. **Mobile OTP sign-in is explicitly out of scope** (Owner creates staff accounts directly).

**User Stories being improved:**  
- `NOTIF-1`: Central 3-Mode Notification Dispatcher (see [notifications_story.md](../user_stories/notifications_story.md))
- `NOTIF-2`: Owner Event Rules & Channel Selection (see [notifications_story.md](../user_stories/notifications_story.md))
- `NOTIF-3`: Zero-Cost Internal Team Messaging via Portal User's WhatsApp (see [notifications_story.md](../user_stories/notifications_story.md))
- `NOTIF-4`: Automatic SPR WhatsApp with SMS Fallback for Official Communications (see [notifications_story.md](../user_stories/notifications_story.md))
- `NOTIF-5`: 1-Click Mode Override & Document Sharing (see [notifications_story.md](../user_stories/notifications_story.md))
- `NOTIF-6`: Non-Blocking Dispatch, Delivery Audit Log & Resend (see [notifications_story.md](../user_stories/notifications_story.md))
- `NOTIF-7`: Scheduled Reminders & Daily Owner Digest (see [notifications_story.md](../user_stories/notifications_story.md))
- `NOTIF-8`: Strict RBAC & Confidentiality on Notification Logs & Settings (see [notifications_story.md](../user_stories/notifications_story.md))
- `NOTIF-9`: Internal Recipient Role Targeting with Owner Fallback (see [notifications_story.md](../user_stories/notifications_story.md))
- `NOTIF-10`: Strict Official-Only Channel Policy for Customer Communications (see [notifications_story.md](../user_stories/notifications_story.md))

**Acceptance Criteria:**

1. **Central 3-Mode Channel Enum & Owner Event Rules (`notification_rules`)**
   - Given an Owner opens **Notifications** (`/notifications`) → **Rules & Settings**
   - When viewing or updating any seeded event rule (e.g., `milestone_100_verify`, `grn_flagged`, `low_stock_alert`, `demand_letter_issued`, `payment_receipt_issued`, `cost_sheet_shared`, `legal_doc_shared`)
   - Then the Owner can toggle `is_enabled` and choose one of the 3 modes:
     - `spr_whatsapp_with_sms_fallback` (*SPR WhatsApp with SMS fallback*)
     - `user_whatsapp` (*Portal User's WhatsApp*)
     - `sms` (*SMS*)
   - And all internal team event rules seed with `user_whatsapp` as their default mode, while official buyer-facing event rules seed with `spr_whatsapp_with_sms_fallback`.

2. **Portal User's WhatsApp Mode (`user_whatsapp`)**
   - Given a notification is triggered with mode `user_whatsapp` (either by default rule or user selection)
   - When the backend prepares the dispatch for a valid recipient phone number
   - Then it generates a sanitized, URL-encoded `https://wa.me/91<10-digit-phone>?text=<message>` deep-link (stripping any restricted pricing fields if recipient is a `Site Engineer`), logs an entry in `notification_logs` (`status = opened_in_user_whatsapp`), and returns the `whatsapp_url` so the frontend opens WhatsApp Web / mobile WhatsApp in one click.

3. **SPR WhatsApp with Automatic SMS Fallback (`spr_whatsapp_with_sms_fallback`)**
   - Given a notification is dispatched with mode `spr_whatsapp_with_sms_fallback`
   - When the SPR WhatsApp provider returns a delivery error or is unavailable
   - Then `NotificationService` automatically invokes the configured SMS provider as fallback
   - And records both the WhatsApp failure reason and the SMS fallback outcome (`status = fallback_sms_sent` or `failed`) in `notification_logs` without raising an unhandled error to the core ERP workflow.

4. **Direct SMS Mode (`sms`) & Safe Local Dev Mock Provider**
   - Given a notification is dispatched with mode `sms`
   - When running in development (`NOTIFICATION_PROVIDER=mock`) or production (`msg91` / configured SMS gateway)
   - Then the SMS provider sends (or logs in mock mode) the rendered text message and records `provider_message_id` and delivery status in `notification_logs`.

5. **1-Click Send Modal with 3-Mode Selector Across Key ERP Flows**
   - Given an Owner or Accounts & Sales user is on **Unit Sales Matrix** (Cost Sheet), **Buyer Collections** (Demand Letter / Payment Receipt), **Legal Documents**, **Material & GRN** (PO / GRN), **Contractors**, or **Vendors**
   - When they click **Notify / Share**
   - Then a compact modal pre-fills the recipient name/phone and rendered message, allows choosing between the **3 modes** (`SPR WhatsApp + SMS fallback`, `User's WhatsApp`, `SMS`), and either dispatches server-side or opens WhatsApp directly while recording the audit log.

6. **Central Delivery Audit Log & 1-Click Resend**
   - Given notifications have been dispatched or opened via WhatsApp
   - When an Owner or Accounts & Sales user views `/notifications` → **Delivery Log**
   - Then they can filter by event, channel mode, status (`sent`, `fallback_sms_sent`, `opened_in_user_whatsapp`, `failed`), or search by recipient phone/name, and click **Resend** on failed entries.

7. **Strict RBAC Isolation & No Mobile OTP**
   - Given a `Site Engineer` is signed in
   - When they query notification logs or settings endpoints
   - Then financial/sales/buyer/payout notification logs are excluded (or `/notifications` settings return `403 Forbidden`), and only `Owner` can mutate `notification_rules` or provider settings
   - And Mobile OTP login is not implemented.

8. **Internal Recipient Role Targeting & Project Owner Fallback (`[T4.2]`)**
   - Given an internal team notification rule or 1-click internal send targets `project_owner` (or any combination of `owner`, `accounts_sales`, `project_owner`, `site_engineer`)
   - When resolving recipients for a project
   - Then active `Project Owner` users assigned to that project receive the message
   - And if no active `Project Owner` is assigned to that project, the resolver automatically falls back to the primary active `Owner` account.

9. **Strict Official-Only Channel Policy for Customer (`buyer`) Messages (`[T4.3]`)**
   - Given a notification rule, dispatch, or resend targets a `buyer`-audience event (Cost Sheets, Token Holds, Bookings, Demand Letters, Payment Receipts, Legal Documents, or `customer_sales_update`)
   - When a caller attempts to configure or dispatch it using `user_whatsapp` (Portal User's Personal WhatsApp)
   - Then the backend rejects the request with `400 Bad Request`
   - And the frontend hides `Portal User's WhatsApp` / `My WhatsApp` on customer rules, send modals, and customer audit logs, permitting only `spr_whatsapp_with_sms_fallback` or `sms`.
