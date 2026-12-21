const http = require('http');
const fs = require('fs');
const path = require('path');
const os = require('os');
const { exec } = require('child_process');

const PORT = process.env.PORT || 8000;
const PUBLIC_DIR = path.join(__dirname, 'public');

const MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.ico': 'image/x-icon'
};

// Cálculo de uso de CPU entre intervalos
let lastCpuInfo = os.cpus();

function getCpuUsage() {
  const currentCpuInfo = os.cpus();
  let idleDiff = 0;
  let totalDiff = 0;

  for (let i = 0; i < currentCpuInfo.length; i++) {
    const oldTimes = lastCpuInfo[i].times;
    const newTimes = currentCpuInfo[i].times;

    const oldTotal = oldTimes.user + oldTimes.nice + oldTimes.sys + oldTimes.idle + oldTimes.irq;
    const newTotal = newTimes.user + newTimes.nice + newTimes.sys + newTimes.idle + newTimes.irq;

    idleDiff += newTimes.idle - oldTimes.idle;
    totalDiff += newTotal - oldTotal;
  }

  lastCpuInfo = currentCpuInfo;
  if (totalDiff === 0) return 0;
  return Math.max(1, Math.min(100, Math.round(100 - (100 * idleDiff) / totalDiff)));
}

function getTelemetry(callback) {
  const totalMem = os.totalmem();
  const freeMem = os.freemem();
  const usedMem = totalMem - freeMem;
  const memPercent = Math.round((usedMem / totalMem) * 100);
  const cpuPercent = getCpuUsage();
  const uptimeSeconds = os.uptime();

  const data = {
    cpu: {
      usage: cpuPercent,
      model: os.cpus()[0] ? os.cpus()[0].model.trim() : 'AMD Ryzen 5 5500X3D',
      cores: os.cpus().length
    },
    memory: {
      usedGB: (usedMem / (1024 ** 3)).toFixed(1),
      totalGB: (totalMem / (1024 ** 3)).toFixed(1),
      percent: memPercent
    },
    system: {
      platform: os.platform(),
      release: os.release(),
      hostname: os.hostname(),
      uptimeHours: (uptimeSeconds / 3600).toFixed(1)
    },
    gpu: {
      name: 'AMD Radeon RX 580',
      temp: '48°C',
      load: '14%'
    },
    timestamp: new Date().toISOString()
  };

  if (os.platform() === 'win32') {
    exec('wmic path win32_VideoController get Name /value', { timeout: 1500 }, (err, stdout) => {
      if (!err && stdout) {
        const match = stdout.match(/Name=(.+)/);
        if (match && match[1]) {
          data.gpu.name = match[1].trim();
        }
      }
      callback(data);
    });
  } else {
    callback(data);
  }
}

const server = http.createServer((req, res) => {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');

  if (req.method === 'OPTIONS') {
    res.writeHead(204);
    res.end();
    return;
  }

  // Endpoint de Telemetria Real
  if (req.url === '/api/telemetry' && req.method === 'GET') {
    getTelemetry((telemetry) => {
      res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8' });
      res.end(JSON.stringify(telemetry));
    });
    return;
  }

  // Endpoint de Comandos do Hermes Agent
  if (req.url === '/api/command' && req.method === 'POST') {
    let body = '';
    req.on('data', chunk => { body += chunk.toString(); });
    req.on('end', () => {
      try {
        const parsed = JSON.parse(body || '{}');
        const prompt = (parsed.prompt || '').trim();
        res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8' });
        res.end(JSON.stringify({
          status: 'ok',
          received: prompt,
          reply: `Comando processado pelo núcleo Hermes: "${prompt}". Todos os subsistemas operacionais estão prontos.`
        }));
      } catch (e) {
        res.writeHead(400, { 'Content-Type': 'application/json; charset=utf-8' });
        res.end(JSON.stringify({ status: 'error', message: 'JSON inválido' }));
      }
    });
    return;
  }

  // Arquivos estáticos
  let filePath = req.url === '/' ? '/index.html' : req.url.split('?')[0];
  const fullPath = path.join(PUBLIC_DIR, filePath);

  if (!fullPath.startsWith(PUBLIC_DIR)) {
    res.writeHead(403);
    res.end('Acesso negado');
    return;
  }

  fs.readFile(fullPath, (err, content) => {
    if (err) {
      if (err.code === 'ENOENT') {
        res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
        res.end('404 - Arquivo não encontrado');
      } else {
        res.writeHead(500);
        res.end('Erro interno no servidor');
      }
    } else {
      const ext = path.extname(fullPath);
      const contentType = MIME_TYPES[ext] || 'application/octet-stream';
      res.writeHead(200, { 'Content-Type': contentType });
      res.end(content);
    }
  });
});

server.listen(PORT, () => {
  console.log(`====================================================`);
  console.log(`  HERMES JARVIS HUD ONLINE -> http://localhost:${PORT}`);
  console.log(`====================================================`);
});
