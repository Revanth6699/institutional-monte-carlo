import {api} from './client'; export const getTelemetry=()=>api.get('/telemetry').then(r=>r.data); export const runBenchmark=()=>api.get('/telemetry/benchmark').then(r=>r.data);
