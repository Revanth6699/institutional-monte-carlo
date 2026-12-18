import {api} from './client'; export const fitRegime=(returns:number[][])=>api.post('/models/regime/fit',{returns}).then(r=>r.data); export const getRegime=()=>api.get('/models/regime/status').then(r=>r.data); export const fitGarch=(returns:number[])=>api.post('/models/garch/fit',{returns}).then(r=>r.data);
export const inferRegime=(returns:number[][])=>api.post('/models/regime/infer',{returns}).then(r=>r.data);
export const fitCopula=(returns:number[][],kind:'gaussian'|'student_t')=>api.post('/models/copula/fit',{returns,kind}).then(r=>r.data);
export const trainSurrogate=(payload:unknown)=>api.post('/models/surrogate/train',payload).then(r=>r.data);
export const getSurrogateStatus=()=>api.get('/models/surrogate/status').then(r=>r.data);
export const predictSurrogate=(features:number[])=>api.post('/models/surrogate/predict',features).then(r=>r.data);
