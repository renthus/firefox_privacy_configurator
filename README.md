# Firefox Privacy Configurator

Este projeto permite aplicar configurações de privacidade no Firefox de maneira simples e automatizada utilizando `user.js`.

## 🔐 Configurações de Privacidade e Segurança Aplicadas

Este projeto aplica configurações avançadas ao Firefox com foco em **privacidade, segurança e redução de rastreamento**. Essas modificações automáticas garantem uma navegação mais segura e discreta, especialmente útil para profissionais de segurança, jornalistas, pesquisadores e qualquer pessoa preocupada com o rastreamento digital.

As configurações são gravadas em `user.js` (com backup automático e opção de restauração), impedindo que o Firefox sobrescreva as alterações ao fechar. O configurador suporta dois níveis de proteção (`balanced` e `strict`), detecção automática do perfil do Firefox (Linux, Snap, Flatpak, Windows e macOS), **DNS sobre HTTPS (DoH)**, proteção contra **fingerprinting (RFP)** e integração opcional com **proxy SOCKS5 do Tor**.

## Como usar

1. **Clone o repositório**:
    ```bash
    git clone https://github.com/renthus/firefox_privacy_configurator.git
    cd firefox_privacy_configurator
    ```

2. **Configure (opcional)**:
    - Por padrão, o arquivo `config.json` vem com `"firefox_profile_path": "auto"`, que detecta automaticamente o perfil padrão do Firefox no seu sistema.
    - Caso queira indicar um perfil específico manualmente:
      - Abra o Firefox, digite `about:support` na barra de endereços e pressione Enter.
      - Localize **"Diretório de Perfil"**, copie o caminho completo e cole em `"firefox_profile_path"` no `config.json` (ou passe via `--profile`).

3. **Instale as dependências**:
    - Crie um ambiente virtual:
      ```bash
      python3 -m venv venv
      ```
    - Ative o ambiente virtual:
      - No Windows:
        ```bash
        .\venv\Scripts\activate
        ```
      - No Linux/Mac:
        ```bash
        source venv/bin/activate
        ```
    - Instale as dependências:
      ```bash
      pip install -r requirements.txt
      ```

4. **Execute o script**:
    ```bash
    python3 main.py                    # aplica nível strict com DoH (padrão)
    python3 main.py --level balanced   # modo equilibrado para uso diário
    python3 main.py --tor              # ativa proxy SOCKS5 local do Tor (127.0.0.1:9050)
    python3 main.py --no-doh           # aplica sem DNS sobre HTTPS
    python3 main.py --restore          # remove/restaura o user.js anterior
    ```
    > Reinicie o Firefox após a execução para que as configurações do `user.js` sejam carregadas.

## Como funciona

O script detecta automaticamente o perfil do Firefox (ou usa o caminho informado em `config.json` / `--profile`), verifica se o navegador está aberto, faz backup de qualquer `user.js` existente (`user.js.bak`) e gera um novo `user.js` com as configurações escolhidas:

### Configurações Detalhadas

| Configuração | Descrição | Benefício | Risco se não aplicada |
|--------------|-----------|-----------|------------------------|
| `browser.contentblocking.category = "strict"` | Ativa Proteção Aprimorada contra Rastreamento (ETP Strict) | Bloqueia rastreadores, cryptominers e fingerprinters | Rastreadores de terceiros acompanham sua navegação |
| `network.cookie.cookieBehavior = 5` | Ativa Total Cookie Protection (dFPI) | Isola cookies por site | Cookies podem cruzar dados entre sites diferentes |
| `privacy.resistFingerprinting = true`<br>`privacy.fingerprintingProtection = true` | Ativa proteção anti-fingerprinting (nível `strict`) | Padroniza fuso horário, canvas e características do navegador | Navegador pode ser identificado de forma única sem cookies |
| `webgl.disabled = true` | Desativa WebGL (nível `strict`) | Reduz superfície de ataque e fingerprinting de GPU | Dados da placa gráfica podem ser usados para identificação |
| `dom.security.https_only_mode = true` | Ativa o modo apenas HTTPS | Garante comunicação criptografada | HTTP permite interceptação de dados |
| `network.trr.mode = 3`<br>`network.trr.uri` | Ativa DNS sobre HTTPS (DoH, padrão Quad9) | Impede vazamento de consultas DNS para o provedor | ISP pode monitorar todos os domínios acessados |
| `media.peerconnection.*`<br>`media.navigator.enabled = false` | Desativa completamente o WebRTC | Bloqueia vazamento de IP real, mesmo com VPN | IP real pode vazar por conexões P2P |
| `toolkit.telemetry.*`<br>`datareporting.*`<br>`app.shield.optoutstudies.enabled = false` | Desativa telemetria e estudos da Mozilla | Impede envio de dados de uso em segundo plano | Metadados de uso são enviados à Mozilla |
| `network.prefetch-next = false`<br>`network.dns.disablePrefetch = true`<br>`network.predictor.enabled = false` | Desativa conexões especulativas e prefetching | Evita requisições automáticas a sites não visitados | Vazamento de DNS/IP para domínios em links da página |
| `privacy.sanitize.sanitizeOnShutdown = true`<br>`privacy.clearOnShutdown_v2.*` | Limpa histórico, cache, cookies e sessões ao fechar (nível `strict`) | Elimina rastros locais automaticamente | Dados de sessão permanecem armazenados localmente |
| `places.history.enabled = false`<br>`privacy.history.custom = true` | Desativa o histórico de navegação (nível `strict`) | Evita registro local de sites visitados | Histórico pode revelar hábitos de navegação |
| `browser.cache.disk.enable = false`<br>`browser.cache.disk_cache_ssl = false`<br>`browser.cache.offline.enable = false` | Desativa cache em disco, SSL e offline (nível `strict`) | Reduz persistência de dados localmente | Arquivos em cache podem ser recuperados por terceiros |
| `signon.rememberSignons = false`<br>`browser.formfill.enable = false` | Desativa salvamento de senhas e preenchimento automático | Protege credenciais e dados sensíveis | Campos podem ser preenchidos ou extraídos indevidamente |
| `geo.enabled = false`<br>`dom.battery.enabled = false`<br>`dom.event.clipboardevents.enabled = false` | Desativa geolocalização, leitura de bateria e eventos de clipboard | Evita coleta de localização e interações | Dados do dispositivo podem ser usados para rastreamento |
| `extensions.pocket.enabled = false`<br>`default.browser.agent.enabled = false` | Desativa Pocket e agente de navegador padrão | Remove integrações externas desnecessárias | Envio de metadados a serviços externos |
| `network.proxy.socks*`<br>`network.proxy.socks_remote_dns = true` | Configura proxy SOCKS5 local do Tor com DNS remoto (via `--tor`) | Encaminha tráfego e DNS pela rede Tor | Sem Tor/VPN, o endereço IP real permanece exposto |

## Contribuições

Se você quiser contribuir, sinta-se à vontade para fazer um fork do repositório e enviar pull requests!

## Desenvolvedores
| [<img src="https://avatars.githubusercontent.com/u/49447595?v=4" width=115><br><sub>Renato Maldonado</sub>](https://github.com/renthus)
| :---: |
