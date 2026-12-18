export type SimulationResult={simulation_id:string;status:string;result?:{paths:number;horizon_days:number;model:string;mean_terminal:number[];median_terminal:number[];terminal_quantiles:{p05:number[];p50:number[];p95:number[]};execution_seconds:number;sample_paths:number[][][]}};
export type ApiError={detail?:string;message?:string};
