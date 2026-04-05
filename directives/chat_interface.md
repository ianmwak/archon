# Chat Interface Directive

**Goal**: Enable a chat interface via Discord that collects conversation data and stores it locally.

**Inputs**:
- Discord Bot Token (stored in `.secrets/discord_token.txt`)

**Tools**:
- `execution/discord_bot.py`: Runs the Discord bot listener.

**Configuration**:
- Data Storage Path: Defined in `config/config.json` (Target: `C:\Users\themo\OneDrive\Documents\money`)

**Workflow**:
1.  **Connect**: Bot connects to Discord gateway using the token.
2.  **Listen**: Bot listens for messages in channels it has access to or DMs.
3.  **Process**:
    -   If the message comes from a user (not self), log it.
    -   **Chat**: (Future) Pass message to LLM and reply. Currently: Echo validation.
4.  **Store**: Append message data (Author, Content, Timestamp) to `messages.jsonl` in the storage path.

**Data Format**:
JSONL (JSON Lines) file where each line is:
`{"timestamp": "ISO8601", "author": "username", "content": "message text", "channel": "channel_name"}`
