"""Original PyTorch implementation of established detectors; see method attribution."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
from runtime_setup import configure_runtime
configure_runtime()
import numpy as np
import torch
from torch import nn
import torch.nn.functional as F

class Autoencoder(nn.Module):
    def __init__(self,d):
        super().__init__()
        self.net=nn.Sequential(nn.Linear(d,64),nn.ReLU(),nn.Linear(64,32),nn.ReLU(),nn.Linear(32,8),nn.ReLU(),nn.Linear(8,32),nn.ReLU(),nn.Linear(32,64),nn.ReLU(),nn.Linear(64,d))
    def forward(self,x): return self.net(x)

class EdgeMLP(nn.Module):
    def __init__(self,d):
        super().__init__()
        self.net=nn.Sequential(nn.Linear(d,64),nn.ReLU(),nn.Linear(64,32),nn.ReLU(),nn.Linear(32,1))
    def forward(self,g): return self.net(g['x']).squeeze(1)

class EdgeSAGELayer(nn.Module):
    """Mean incoming [neighbor embedding || flow attributes], then combine with self.

    Lo et al.'s reference code includes neighbor states in edge messages.
    Both flow directions are propagated, retaining every parallel flow.
    """
    def __init__(self,hd,ed,out):
        super().__init__(); self.message=nn.Linear(hd+ed,out); self.update=nn.Linear(hd+out,out)
    def forward(self,h,x,src,dst):
        messages=self.message(torch.cat([h[src],x],1))
        aggregated=torch.zeros((len(h),messages.shape[1]),dtype=h.dtype)
        aggregated.index_add_(0,dst,messages)
        degree=torch.bincount(dst,minlength=len(h)).clamp(min=1).to(h.dtype).unsqueeze(1)
        return F.relu(self.update(torch.cat([h,aggregated/degree],1)))

class EGraphSAGE(nn.Module):
    def __init__(self,d,hidden=32):
        super().__init__(); self.d=d
        self.layers=nn.ModuleList([EdgeSAGELayer(d,d,hidden),EdgeSAGELayer(hidden,d,hidden)])
        self.head=nn.Linear(2*hidden,1)
    def forward(self,g):
        h=torch.ones((g['nodes'],self.d),dtype=g['x'].dtype)
        src=torch.cat([g['src'],g['dst']]); dst=torch.cat([g['dst'],g['src']])
        x=torch.cat([g['x'],g['x']])
        for layer in self.layers: h=layer(h,x,src,dst)
        return self.head(torch.cat([h[g['src']],h[g['dst']]],1)).squeeze(1)

def make_graphs(df,x,rewire=False,seed=123):
    """Labels are never used to construct endpoint indices or graph attributes."""
    graphs=[]; rng=np.random.default_rng(seed)
    for w,idx in df.groupby('window',sort=True).indices.items():
        a=df.iloc[idx]
        endpoints=np.concatenate([a.IPV4_SRC_ADDR.to_numpy(),a.IPV4_DST_ADDR.to_numpy()])
        _,inverse=np.unique(endpoints,return_inverse=True)
        src=inverse[:len(a)]; dst=inverse[len(a):]
        if rewire: dst=rng.permutation(dst)
        graphs.append({'window':int(w),'idx':idx,'x':torch.tensor(x[idx],dtype=torch.float32),'src':torch.tensor(src,dtype=torch.long),'dst':torch.tensor(dst,dtype=torch.long),'nodes':int(inverse.max()+1),'y':torch.tensor(a.Label.to_numpy(),dtype=torch.float32)})
    return graphs

def graph_scores(model,graphs,n):
    scores=np.empty(n,dtype=np.float64); model.eval()
    with torch.no_grad():
        for g in graphs: scores[g['idx']]=model(g).numpy()
    return scores

def ae_scores(model,x):
    model.eval(); result=[]
    with torch.no_grad():
        for a in np.array_split(x,max(1,int(np.ceil(len(x)/4096)))):
            t=torch.tensor(a,dtype=torch.float32); result.extend(((model(t)-t)**2).mean(1).numpy())
    return np.asarray(result,dtype=float)
