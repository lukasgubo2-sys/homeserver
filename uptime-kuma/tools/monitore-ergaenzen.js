// Ergänzt Monitore in einem schon eingerichteten Uptime Kuma (siehe einrichten.js).
// Monitore, deren Name schon existiert, werden übersprungen – kann also mehrfach laufen.
// Music Assistant hat absichtlich keinen Monitor: es wird über HA bewusst ein-/ausgeschaltet.
// Aufruf:
//   docker cp tools/monitore-ergaenzen.js uptime-kuma:/tmp/ && docker exec -e KUMA_USER=admin \
//     -e KUMA_PASS=... uptime-kuma node /tmp/monitore-ergaenzen.js
const { io } = require("/app/node_modules/socket.io-client");

const SERVER = "192.168.178.140";
const { KUMA_USER, KUMA_PASS } = process.env;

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
// Listen, die der Server nach dem Login von sich aus schickt
const liste = (event) => new Promise((r) => socket.once(event, r));

const basis = {
    interval: 60, retryInterval: 60, maxretries: 2, resendInterval: 0,
    accepted_statuscodes: ["200-299"], conditions: [],
    kafkaProducerBrokers: [], kafkaProducerSaslOptions: {},
};
const http = (name, url) => ({ ...basis, type: "http", name, url, method: "GET", maxredirects: 10, timeout: 48 });
const docker = (name, container, dockerHostId) => ({ ...basis, type: "docker", name, docker_container: container, docker_host: dockerHostId });

(async () => {
    await new Promise((r) => socket.on("connect", () => r()));
    const monitorList = liste("monitorList");
    const dockerHostList = liste("dockerHostList");
    const notificationList = liste("notificationList");
    await call("login", { username: KUMA_USER, password: KUMA_PASS, token: "" });

    const vorhanden = new Set(Object.values(await monitorList).map((m) => m.name));
    const dockerHostId = (await dockerHostList)[0].id;
    const notificationIDList = Object.fromEntries((await notificationList).map((n) => [n.id, true]));

    const monitore = [
        http("Homepage", `http://${SERVER}:3003/`),
        docker("Container: AirPlay (Musikanlage)", "airplay", dockerHostId),
    ];
    for (const m of monitore) {
        if (vorhanden.has(m.name)) { console.log("Schon vorhanden:", m.name); continue; }
        const res = await call("add", { ...m, notificationIDList });
        console.log("Monitor angelegt:", m.name, res.monitorID);
    }
    socket.close();
})().catch((e) => { console.error("FEHLER:", e.message); process.exit(1); });
