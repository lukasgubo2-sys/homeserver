import "timezone"
import "date"
import "join"
import "array"
import "internal/debug"
option location = timezone.location(name: "Europe/Berlin")
basisBis = time(v: "${basis_bis}")
heute = date.truncate(t: now(), unit: 1d)
tage = (ent) => from(bucket: "ha_langzeit")
    |> range(start: 2026-11-13T23:00:00Z, stop: heute)
    |> filter(fn: (r) => r._field == "value" and r.entity_id == ent)
    |> aggregateWindow(every: 10m, fn: last, createEmpty: true)
    |> fill(usePrevious: true)
    |> aggregateWindow(every: 1d, fn: mean, createEmpty: false, timeSrc: "_start")
    |> group()
    |> keep(columns: ["_time", "_value"])
temp = tage(ent: "waermepumpe_aussentemperatur")
kwh = from(bucket: "ha_langzeit")
    |> range(start: 2026-11-13T23:00:00Z, stop: heute)
    |> filter(fn: (r) => r._field == "value" and r.entity_id == "waermepumpe_stromverbrauch_dieses_jahr")
    |> aggregateWindow(every: 1d, fn: max, createEmpty: true, timeSrc: "_start")
    |> fill(usePrevious: true)
    |> difference(nonNegative: true)
    |> group()
    |> keep(columns: ["_time", "_value"])
    |> filter(fn: (r) => r._time >= 2026-11-14T23:00:00Z)
tag = join.inner(left: kwh, right: temp, on: (l, r) => l._time == r._time, as: (l, r) => ({_time: l._time, kwh: l._value, t: r._value}))
st = tag
    |> filter(fn: (r) => r._time < basisBis)
    |> reduce(identity: {n: 0.0, sx: 0.0, sy: 0.0, sxy: 0.0, sxx: 0.0},
        fn: (r, accumulator) => ({n: accumulator.n + 1.0, sx: accumulator.sx + r.t, sy: accumulator.sy + r.kwh,
            sxy: accumulator.sxy + r.t * r.kwh, sxx: accumulator.sxx + r.t * r.t}))
    |> findRecord(fn: (key) => true, idx: 0)
steigung = (st.n * st.sxy - st.sx * st.sy) / (st.n * st.sxx - st.sx * st.sx)
achse = (st.sy - steigung * st.sx) / st.n
vergleich = tag
    |> map(fn: (r) => {
        e = achse + steigung * r.t
        erw = if e < 4.0 then 4.0 else e
        return {_time: r._time, t: r.t, kwh: r.kwh, erw: erw, abw: (r.kwh / erw - 1.0) * 100.0, nachher: r._time >= basisBis}
    })
