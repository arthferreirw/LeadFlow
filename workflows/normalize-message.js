const body = $input.first().json.body;
const ignored = (reason) => [{ json: { ignored: true, reason } }];

if (!body || typeof body !== 'object') {
  throw new Error('Invalid event');
}

if (body.event !== 'messages.upsert') {
  return ignored('other_event');
}

const data = body.data;
const key = data?.key;

if (
  !body.instance ||
  !key?.id ||
  typeof key.remoteJid !== 'string' ||
  !key.remoteJid
) {
  throw new Error('Invalid message');
}

if (key.fromMe === true) {
  return ignored('own_message');
}

if (key.remoteJid.endsWith('@g.us')) {
  return ignored('group');
}

const message = data?.message;
const text = message?.conversation ?? message?.extendedTextMessage?.text;

if (typeof text !== 'string' || !text.trim()) {
  return ignored('no_text');
}

const timestamp = Number(data?.messageTimestamp);
if (!Number.isFinite(timestamp) || timestamp <= 0) {
  throw new Error('Invalid message timestamp');
}

return [
  {
    json: {
      instance_id: String(body.instance),
      external_contact_id: key.remoteJid,
      external_conversation_id: key.remoteJid,
      external_message_id: String(key.id),
      display_name: typeof data.pushName === 'string' ? data.pushName : null,
      text: text.trim(),
      provider_timestamp: new Date(timestamp * 1000).toISOString(),
    },
  },
];
