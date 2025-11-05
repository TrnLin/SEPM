# Integrations Quick Start Guide

Quick reference for setting up Jira and Slack integrations.

## 📋 Overview

| Integration | What It Does | When |
|------------|--------------|------|
| **Jira** | Creates issues | PR opened |
| **Slack** | Sends messages | PR opened, merged, closed |

Both integrations are **optional** and work independently!

## 🚀 Quick Setup

### Slack (Easiest - 5 minutes)

1. **Create Incoming Webhook:**
   - Go to [https://api.slack.com/apps](https://api.slack.com/apps)
   - Create New App → From scratch
   - Enable **Incoming Webhooks**
   - Add webhook to your channel
   - Copy the webhook URL

2. **Add to `.env`:**
   ```bash
   SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
   ```

3. **Done!** Test by creating a PR

### Jira (10 minutes)

1. **Get API Token:**
   - Go to [https://id.atlassian.com/manage-profile/security/api-tokens](https://id.atlassian.com/manage-profile/security/api-tokens)
   - Create API token
   - Copy the token

2. **Find Project Key:**
   - Open any Jira issue: `PROJ-123` → Key is **PROJ**
   - Or check Project Settings → Details

3. **Add to `.env`:**
   ```bash
   JIRA_URL=https://your-domain.atlassian.net
   JIRA_EMAIL=your-email@example.com
   JIRA_API_TOKEN=your_token_here
   JIRA_PROJECT_KEY=PROJ
   ```

4. **Done!** Test by opening a PR

## 📝 Complete `.env` Example

```bash
# Database Configuration
DATABASE_URL=postgresql://lintran@localhost:5432/github_pr_automation_dev

# GitHub Webhook Configuration
GITHUB_WEBHOOK_SECRET=your_github_webhook_secret

# Jira Configuration (Optional)
JIRA_URL=https://yourcompany.atlassian.net
JIRA_EMAIL=your-email@company.com
JIRA_API_TOKEN=ATATT3xFfGF0123456789
JIRA_PROJECT_KEY=DEV

# Slack Configuration (Optional)
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/T012345/B012345/abc123xyz789

# Application Configuration
ENVIRONMENT=development
LOG_LEVEL=DEBUG

# Server Configuration
HOST=0.0.0.0
PORT=8000
```

## 🎯 What Happens When You Open a PR

```
PR Opened on GitHub
        ↓
   Webhook Received
        ↓
   ┌────────────┐
   │ Save to DB │
   └────┬───────┘
        ↓
   ┌────────────────────────┐
   │ Jira Issue Created     │  ← If configured
   │ "New PR #42: Title"    │
   └────────────────────────┘
        ↓
   ┌────────────────────────┐
   │ Slack Message Sent     │  ← If configured
   │ "🔔 New PR #42"        │
   └────────────────────────┘
```

## 📊 Notification Matrix

| GitHub Event | Jira | Slack |
|-------------|------|-------|
| PR Opened | ✅ Creates Issue | 🔔 Notification |
| PR Merged | ❌ No action | ✅ Celebration |
| PR Closed | ❌ No action | ❌ Notification |

## 🔍 Testing Your Setup

### Test Slack
```bash
# Check if configured
cd backend
poetry run python -c "from app.utils.slack_service import slack_service; print(f'Configured: {slack_service.is_configured()}')"
```

### Test Jira
```bash
# Check if configured
cd backend
poetry run python -c "from app.utils.jira_service import jira_service; print(f'Configured: {jira_service.is_configured()}')"
```

### Test Both
1. Create a new PR in GitHub
2. Check the logs:
   ```bash
   tail -f app.log | grep -E "(Jira|Slack)"
   ```
3. Look for:
   - ✅ "Jira issue created: PROJ-123"
   - ✅ "Slack notification sent successfully"

## 🐛 Troubleshooting

### Slack Not Working

```bash
# Check configuration
echo $SLACK_WEBHOOK_URL

# Should start with: https://hooks.slack.com/services/
```

**Common Issues:**
- ❌ URL doesn't start with `https://hooks.slack.com/services/`
- ❌ Extra spaces in the URL
- ❌ Webhook was deleted in Slack

**Fix:** Create a new webhook in Slack

### Jira Not Working

```bash
# Check configuration
echo $JIRA_URL
echo $JIRA_PROJECT_KEY
```

**Common Issues:**
- ❌ Wrong project key (check in Jira)
- ❌ Invalid API token (regenerate)
- ❌ No permission to create issues
- ❌ Wrong Jira URL format

**Fix:** Verify all credentials in Jira

### Neither Working

Check if `.env` file is loaded:
```bash
cd backend
poetry run python -c "from app.config import settings; print(settings.slack_webhook_url[:30] if settings.slack_webhook_url else 'NOT SET')"
```

## 🎨 Example Messages

### Slack Message Preview
```
🔔 New Pull Request #42

Repository:              Author:
TrnLin/SEPM-test-app    TrnLin

Title:
Add user authentication feature

[View Pull Request on GitHub]

Please review this pull request when you have a chance! 👀
```

### Jira Issue Preview
```
Summary: New PR #42: Add user authentication feature

Description:
A new pull request has been created:

Repository: TrnLin/SEPM-test-app
PR Number: #42
Title: Add user authentication feature
Author: TrnLin
URL: https://github.com/TrnLin/SEPM-test-app/pull/42

Please review the pull request.

Type: Task
```

## 🔧 Advanced Configuration

### Disable Jira, Keep Slack
Just remove/empty Jira variables from `.env`:
```bash
JIRA_URL=
JIRA_EMAIL=
JIRA_API_TOKEN=
JIRA_PROJECT_KEY=
```

### Disable Slack, Keep Jira
Just remove/empty Slack variable from `.env`:
```bash
SLACK_WEBHOOK_URL=
```

### Disable Both
Remove/empty all integration variables. The app still works perfectly!

## 📚 Detailed Documentation

- **Slack Setup**: See `SETUP_SLACK.md`
- **Jira Setup**: See `SETUP_JIRA.md`
- **Jira Project Key**: See `SETUP_JIRA.md` section "How to Find Project Key"

## ✅ Quick Checklist

Before going live:

- [ ] `.env` file created and configured
- [ ] Slack webhook URL added (if using Slack)
- [ ] Jira credentials added (if using Jira)
- [ ] Tested by creating a test PR
- [ ] Checked Slack channel for message
- [ ] Checked Jira project for issue
- [ ] Reviewed app.log for any errors

## 🆘 Get Help

1. Check the logs: `tail -f app.log`
2. Verify configuration: Review `.env` file
3. Test manually: Use the test commands above
4. Read detailed docs: `SETUP_SLACK.md` or `SETUP_JIRA.md`

## 🎉 Success Indicators

You'll know it's working when:

✅ Logs show: "Slack notification sent successfully"
✅ Logs show: "Jira issue created: PROJ-123"
✅ Slack channel receives formatted messages
✅ Jira project has new issues for each PR
✅ Webhook response includes integration data

## 💡 Pro Tips

1. **Start with Slack** - It's easier to set up
2. **Test with a dummy repo** - Don't spam your team
3. **Use a test channel** - Try it out first
4. **Check logs regularly** - Catch issues early
5. **Keep tokens secret** - Never commit `.env` to git

---

**Ready to go?** Update your `.env` file and create a PR! 🚀

