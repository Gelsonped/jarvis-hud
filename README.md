# Hermes Jarvis HUD

Interface futurista estilo **JARVIS / HAL 9000** com telemetria real de hardware, reconhecimento de voz em Português (`pt-BR`), síntese vocal (TTS com 3 perfis) e 5 módulos operacionais integrados para o **Hermes Agent**.

## Como instalar no Hermes Agent

1. Extraia a pasta `hermes-jarvis-hud` dentro do diretório de interfaces/projetos do seu Hermes Agent (ex.: `C:\hermes\hermes-jarvis-hud`).
2. Abra o terminal na pasta ou dê um duplo clique em **`instalar-e-iniciar.bat`** (Windows) ou execute `node server.js`.
3. Acesse **`http://localhost:8000`** no navegador (ou configure o lançador silencioso do Hermes para apontar para esta porta).

## Funcionalidades Incluídas
- **Reator Central Reativo à Voz:** Clique no núcleo central ou diga *"Jarvis"* para ativar o reconhecimento de voz contínuo.
- **3 Perfis Vocais TTS:** *HAL-9000 (Grave Calmo)*, *Jarvis Tático* e *Assistente Neutro*.
- **3 Paletas Cósmicas + Modo Claro/Escuro:** *Azul Cobalto*, *Verde Esmeralda* e *Ciano Orbital*.
- **Telemetria Real via Node.js:** Leitura direta de CPU, Memória RAM, Uptime e GPU pelo endpoint `/api/telemetry`.
- **5 Módulos Integrados:** Simulação Solar Fotovoltaica, CRM de Leads, Diagnóstico PC, Nova Conversa e Configuração.
