"""Native editable Word equations and matching scientific equation figures."""
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def r(t):
    node=OxmlElement('m:r');text=OxmlElement('m:t');text.text=t;node.append(text);return node
def box(name,items):
    node=OxmlElement('m:'+name)
    for item in items:node.append(r(item) if isinstance(item,str) else item)
    return node
def sub(base,index):return box('sSub',[box('e',[base]),box('sub',[index])])
def sup(base,index):return box('sSup',[box('e',base if isinstance(base,list) else [base]),box('sup',[index])])
def both(base,index,power):return box('sSubSup',[box('e',[base]),box('sub',[index]),box('sup',[power])])
def hat(base):
    prop=OxmlElement('m:accPr');char=OxmlElement('m:chr');char.set(qn('m:val'),'̂');prop.append(char)
    return box('acc',[prop,box('e',[base])])

def key(value):return 'ae' if value.startswith('s_AE') else 'message' if value.startswith('m_') else 'update' if value.startswith('h_') else 'head'

def native(value):
    k=key(value)
    if k=='ae':
        frac=box('f',[box('num',['1']),box('den',['d'])])
        props=OxmlElement('m:naryPr');char=OxmlElement('m:chr');char.set(qn('m:val'),'∑');props.append(char)
        summ=box('nary',[props,box('sub',['j = 1']),box('sup',['d']),box('e',[sup(['(',sub('x','j'),' − ',sub(hat('x'),'j'),')'],'2')])])
        items=[sub('s','AE'),'(x) = ',frac,summ]
    elif k=='message':items=[both('m','uv','(k)'),' = ',both('W','msg','(k)'),'[',both('h','u','(k−1)'),' ‖ ',sub('x','uv'),'] + ',both('b','msg','(k)')]
    elif k=='update':items=[both('h','v','(k)'),' = ReLU(',both('W','update','(k)'),'[',both('h','v','(k−1)'),' ‖ ',sub('mean','u'),' ',both('m','uv','(k)'),'] + ',both('b','update','(k)'),')']
    else:items=[sub('s','E'),'(u,v) = ',sup('w','T'),'[',both('h','u','(2)'),' ‖ ',both('h','v','(2)'),'] + b']
    return box('oMath',items)

LATEX={
 'ae':r'$s_{\mathrm{AE}}(x)=\frac{1}{d}\sum_{j=1}^{d}(x_j-\widehat{x}_j)^2$',
 'message':r'$m_{uv}^{(k)}=W_{\mathrm{msg}}^{(k)}[h_u^{(k-1)}\Vert x_{uv}]+b_{\mathrm{msg}}^{(k)}$',
 'update':r'$h_v^{(k)}=\mathrm{ReLU}(W_{\mathrm{update}}^{(k)}[h_v^{(k-1)}\Vert\mathrm{mean}_u\ m_{uv}^{(k)}]+b_{\mathrm{update}}^{(k)})$',
 'head':r'$s_{\mathrm{E}}(u,v)=w^T[h_u^{(2)}\Vert h_v^{(2)}]+b$'
}
def figure(value,root):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    k=key(value);p=root/'figures'/f'equation_{k}.png'
    f=plt.figure(figsize=(7,.45));f.text(.01,.35,LATEX[k],fontsize=12 if k!='update' else 10)
    f.savefig(p,dpi=300,bbox_inches='tight',pad_inches=.04);plt.close(f);return p
