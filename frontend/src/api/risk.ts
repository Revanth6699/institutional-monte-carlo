import {api} from './client'; export const portfolioRisk=(payload:unknown)=>api.post('/risk/portfolio',payload).then(r=>r.data); export const stressPortfolio=(payload:unknown)=>api.post('/risk/stress',payload).then(r=>r.data);
export const backtestRisk=(payload:unknown)=>api.post('/risk/backtest',payload).then(r=>r.data);
export const historicalStress=(payload:unknown)=>api.post('/risk/stress/historical',payload).then(r=>r.data);
export const marketHistoricalStress=(payload:unknown)=>api.post('/risk/stress/historical/from-market',payload).then(r=>r.data);
export const factorStress=(payload:unknown)=>api.post('/risk/stress/factors',payload).then(r=>r.data);
