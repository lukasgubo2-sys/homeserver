// Richtet Uptime Kuma einmalig ein: Admin-Konto, Docker-Zugriff, Benachrichtigung über
// Home Assistant aufs iPhone und die Monitore für alle Dienste.
// Läuft im Container (dort ist socket.io-client vorhanden):
//   docker cp tools/einrichten.js uptime-kuma:/tmp/ && docker exec -e KUMA_USER=admin \
//     -e KUMA_PASS=... -e HA_TOKEN=... uptime-kuma node /tmp/einrichten.js
const { io } = require("/app/node_modules/socket.io-client");

const SERVER = "192.168.178.140";
const { KUMA_USER, KUMA_PASS, HA_TOKEN } = process.env;

const socket = io("http://localhost:3001", { transports: ["websocket"] });
const call = (event, ...args) =>
    new Promise((resolve, reject) => {
        const timer = setTimeout(() => reject(new Error(`${event}: keine Antwort`)), 20000);
        socket.emit(event, ...args, (res) => {
            clearTimeout(timer);
            if (res && res.ok === false) reject(new Error(`${event}: ${res.msg}`));
            else resolve(res);
        });
    });

const basis = {
    interval: 60,
    retryInterval: 60,
    maxretries: 2,           // erst nach 3 Fehlschlägen hintereinander melden
    resendInterval: 0,
    accepted_statuscodes: ["200-299"],
    conditions: [],
    kafkaProducerBrokers: [],
    kafkaProducerSaslOptions: {},
};

const http = (name, url) => ({ ...basis, type: "http", name, url, method: "GET", maxredirects: 10, timeout: 48 });
const docker = (name, container, dockerHostId) => ({ ...basis, type: "docker", name, docker_container: container, docker_host: dockerHostId });
const ping = (name, hostname) => ({ ...basis, type: "ping", name, hostname });

(async () => {
    await new Promise((r) => socket.on("connect", () => r()));
    try {
        await call("setup", KUMA_USER, KUMA_PASS);
        console.log("Admin-Konto angelegt");
    } catch (e) {
        console.log("Admin-Konto existiert schon:", e.message);
    }
    await call("login", { username: KUMA_USER, password: KUMA_PASS, token: "" });

    const dockerHost = await call("addDockerHost",
        { name: "Homeserver", dockerType: "socket", dockerDaemon: "/var/run/docker.sock" }, null);
    const dockerHostId = dockerHost.id;
    console.log("Docker-Host", dockerHostId);

    const notif = await call("addNotification", {
        name: "iPhone (über Home Assistant)",
        type: "HomeAssistant",
        homeAssistantUrl: `http://${SERVER}:8123`,
        longLivedAccessToken: HA_TOKEN,
        notificationService: "mobile_app_iphone_lukas",
        isDefault: true,
        applyExisting: true,
    }, null);
    const notificationIDList = { [notif.id]: true };
    console.log("Benachrichtigung", notif.id);

    const monitore = [
        http("Home Assistant", `http://${SERVER}:8123/manifest.json`),
        http("Grafana", `http://${SERVER}:3000/api/health`),
        http("Jellyfin", `http://${SERVER}:8096/health`),
        http("ESPHome", `http://${SERVER}:6052/`),
        http("JDownloader", `http://${SERVER}:5800/`),
        http("AdGuard Weboberfläche", `http://${SERVER}:3002/login.html`),
        { ...basis, type: "dns", name: "AdGuard DNS", hostname: "google.com",
          dns_resolve_server: SERVER, port: 53, dns_resolve_type: "A" },
        docker("Container: InfluxDB", "influxdb", dockerHostId),
        docker("Container: Tailscale", "tailscale", dockerHostId),
        ping("Wohnzimmer-Display", "192.168.178.147"),
        ping("Fritzbox", "192.168.178.1"),
    ];
    for (const m of monitore) {
        const res = await call("add", { ...m, notificationIDList });
        console.log("Monitor angelegt:", m.name, res.monitorID);
    }
    socket.close();
})().catch((e) => { console.error("FEHLER:", e.message); process.exit(1); });
