/**
 * whatsapp_bridge.js — AI-Завуч WhatsApp Bridge
 *
 * Слушает группу "Aqbobek" и пересылает сообщения в FastAPI для классификации.
 * Запуск: node whatsapp_bridge.js
 * Первый запуск: сканируй QR в WhatsApp → Связанные устройства
 */

const { Client, LocalAuth } = require('whatsapp-web.js');
const qrcode = require('qrcode-terminal');
const axios = require('axios');
const fs = require('fs');

// ─── Config ────────────────────────────────────────────────────────────────
const FASTAPI_URL = process.env.FASTAPI_URL || 'http://localhost:8000';
const WA_GROUP_FILTER = process.env.WA_GROUP_NAME || 'Aqbobek';

// ─── Ищем Chrome на Windows ───────────────────────────────────────────────
const CHROME_PATHS = [
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
  process.env.LOCALAPPDATA + '\\Google\\Chrome\\Application\\chrome.exe',
  'C:\\Program Files\\Chromium\\Application\\chrome.exe',
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe', // Edge как запасной
];

const executablePath = CHROME_PATHS.find(p => {
  try { return fs.existsSync(p); } catch { return false; }
});

if (!executablePath) {
  console.error('❌ Chrome/Edge не найден! Установи Google Chrome: https://www.google.com/chrome/');
  process.exit(1);
}
console.log(`🌐 Используем браузер: ${executablePath}`);

// ─── WhatsApp Client ───────────────────────────────────────────────────────
const client = new Client({
  authStrategy: new LocalAuth({ clientId: 'ai-zavuch' }),
  puppeteer: {
    executablePath,
    headless: true,
    args: [
      '--no-sandbox',
      '--disable-setuid-sandbox',
      '--disable-dev-shm-usage',
      '--disable-accelerated-2d-canvas',
      '--no-first-run',
      '--no-zygote',
      '--disable-gpu',
      '--disable-extensions',
    ],
  },
});

// ─── QR Code (первый запуск) ───────────────────────────────────────────────
client.on('qr', (qr) => {
  console.log('\n📱 Отсканируй QR в WhatsApp → Связанные устройства:\n');
  qrcode.generate(qr, { small: true });
});

// ─── Загрузка ──────────────────────────────────────────────────────────────
client.on('loading_screen', (percent, message) => {
  process.stdout.write(`\r⏳ Загрузка WhatsApp Web: ${percent}% — ${message}   `);
});

// ─── Готов ─────────────────────────────────────────────────────────────────
client.on('ready', async () => {
  console.log('\n✅ WhatsApp подключён и готов к работе');
  console.log(`🔍 Фильтр группы: "${WA_GROUP_FILTER}"`);
  console.log(`📡 FastAPI URL: ${FASTAPI_URL}`);

  // Проверяем доступность бэкенда
  try {
    await axios.get(`${FASTAPI_URL}/`);
    console.log('✅ FastAPI бэкенд доступен\n');
  } catch {
    console.warn('⚠️  FastAPI бэкенд недоступен — убедись что uvicorn запущен\n');
  }
});

// ─── Разрыв соединения ─────────────────────────────────────────────────────
client.on('disconnected', (reason) => {
  console.warn(`⚠️  WhatsApp отключён: ${reason}`);
  console.log('🔄 Перезапуск через 5 секунд...');
  setTimeout(() => client.initialize(), 5000);
});

// ─── Главный обработчик сообщений ─────────────────────────────────────────
client.on('message', async (msg) => {
  // Игнорируем системные сообщения и статусы
  if (msg.type !== 'chat' || msg.isStatus) return;

  const chat = await msg.getChat();

  // Только нужная группа
  if (!chat.isGroup || !chat.name.includes(WA_GROUP_FILTER)) return;

  const contact = await msg.getContact();
  const sender = contact.pushname || contact.number;
  const text = msg.body?.trim();

  if (!text) return; // Игнорируем пустые / медиа-only сообщения

  const timestamp = new Date().toISOString();
  console.log(`\n[${timestamp}] [${chat.name}]`);
  console.log(`  👤 ${sender}: ${text}`);

  // Отправляем в FastAPI
  try {
    const res = await axios.post(
      `${FASTAPI_URL}/api/whatsapp/message`,
      {
        text,
        sender,
        chat_name: chat.name,
        timestamp,
        message_id: msg.id._serialized,
      },
      { timeout: 10_000 }
    );

    const { action, reply, intent } = res.data;
    console.log(`  → intent: ${intent} | action: ${action}`);

    // Если агент сформулировал ответ — отправляем в чат
    if (reply) {
      await msg.reply(reply);
      console.log(`  ✉️  Ответ отправлен: "${reply}"`);
    }
  } catch (err) {
    if (err.response) {
      console.error(`  ❌ FastAPI [${err.response.status}]:`, err.response.data);
    } else {
      console.error(`  ❌ Ошибка подключения к FastAPI:`, err.message);
    }
  }
});

// ─── Инициализация ─────────────────────────────────────────────────────────
console.log('🚀 AI-Завуч WhatsApp Bridge запускается...');
client.initialize();
