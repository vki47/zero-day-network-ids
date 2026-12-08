"""Meaningful graph checks: dependence on edges, equivariance and rewiring degrees."""
from models import *
import json
import pandas as pd

def main():
    torch.manual_seed(7)
    d=pd.DataFrame({'window':[1]*5,'IPV4_SRC_ADDR':['a','a','b','b','c'],'IPV4_DST_ADDR':['b','c','c','a','a'],'Label':[0,1,0,1,0]})
    x=np.arange(20,dtype=np.float32).reshape(5,4)/20
    g=make_graphs(d,x)[0];r=make_graphs(d,x,True)[0];m=EGraphSAGE(4)
    s=m(g).detach().numpy()
    # The topology/attributes are independent of labels.
    modified=d.copy();modified['Label']=1-modified.Label
    g2=make_graphs(modified,x)[0]
    assert torch.equal(g['src'],g2['src']) and torch.equal(g['dst'],g2['dst']) and torch.equal(g['x'],g2['x'])
    assert np.array_equal(s,m(g2).detach().numpy())
    # Consistent permutation of endpoint node indices must not alter flow scores.
    perm=torch.tensor([2,0,1]);gp=dict(g);gp['src']=perm[g['src']];gp['dst']=perm[g['dst']]
    assert np.allclose(s,m(gp).detach().numpy(),atol=1e-6)
    changed=dict(g);changed['x']=g['x']+1
    assert not np.allclose(s,m(changed).detach().numpy())
    assert torch.equal(torch.bincount(g['src']),torch.bincount(r['src']))
    assert torch.equal(torch.bincount(g['dst']),torch.bincount(r['dst']))
    # Isolated-layer reference aggregation must equal a hand computed mean.
    layer=EdgeSAGELayer(4,4,3);h=torch.ones((3,4));src=g['src'];dst=g['dst'];xt=g['x']
    messages=layer.message(torch.cat([h[src],xt],1));expected=torch.stack([messages[dst==v].mean(0) for v in range(3)])
    expected=F.relu(layer.update(torch.cat([h,expected],1)))
    assert torch.allclose(expected,layer(h,xt,src,dst),atol=1e-6)
    result={'label_independence':True,'node_permutation_equivariance':True,'edge_attribute_dependence':True,'rewiring_preserves_directed_degrees':True,'aggregation_matches_hand_computed_mean':True}
    (ROOT/'results').mkdir(exist_ok=True)
    (ROOT/'results/method_checks.json').write_text(json.dumps(result,indent=2));print(result)
if __name__=='__main__':main()
