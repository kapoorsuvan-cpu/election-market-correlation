import numpy as np,torch,json,time
from tokenizers import Tokenizer
from transformers import BertModel
from pathlib import Path
root=Path('cache/embeddings')
torch.set_num_threads(5)
model=BertModel.from_pretrained(str(root/'minilm'),local_files_only=True).eval()
tok=Tokenizer.from_file(str(root/'minilm/tokenizer.json'))
tok.no_truncation();tok.no_padding()
rows=json.load(open(root/'texts.json'))
parts=[]
for i,enc in enumerate(tok.encode_batch([r[3] for r in rows],add_special_tokens=False)):
 for j in range(0,len(enc.ids),254):parts.append((i,[101]+enc.ids[j:j+254]+[102]))
parts.sort(key=lambda x:len(x[1]))
vec=np.zeros((len(rows),384));t=time.time()
print(len(parts),'segments',flush=True)
with torch.inference_mode():
 for start in range(0,len(parts),32):
  batch=parts[start:start+32]
  n=len(batch[-1][1])
  ids=torch.tensor([a+[0]*(n-len(a)) for _,a in batch])
  mask=(ids!=0).long()
  hidden=model(input_ids=ids,attention_mask=mask).last_hidden_state
  v=(hidden*mask[:,:,None]).sum(1).numpy()
  for j,(k,_) in enumerate(batch):vec[k]+=v[j]
  if start%1600==0:print(start,n,round(time.time()-t,1),flush=True)
norm=np.linalg.norm(vec,axis=1,keepdims=True)
assert (norm>0).all()
np.save(root/'vectors.npy',vec/norm)
print('done',round(time.time()-t,1))
