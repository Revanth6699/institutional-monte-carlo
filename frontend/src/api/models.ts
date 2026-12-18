import {api} from './client'; export const fitRegime=(returns:number[][])=>api.post('/models/regime/fit',{returns}).then(r=>r.data); export const getRegime=()=>api.get('/models/regime/status').then(r=>r.data); export const fitGarch=(returns:number[])=>api.post('/models/garch/fit',{returns}).then(r=>r.data);
export const inferRegime=(returns:number[][])=>api.post('/models/regime/infer',{returns}).then(r=>r.data);
export const fitCopula=(returns:number[][],kind:'gaussian'|'student_t')=>api.post('/models/copula/fit',{returns,kind}).then(r=>r.data);
