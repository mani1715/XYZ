import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.cm import ScalarMappable

report=json.load(open('artifacts/validation.json'))
data=np.load('artifacts/explanations.npz')
features=pd.read_csv('artifacts/reference.csv',nrows=0).columns
cmap=LinearSegmentedColormap.from_list('values',['#177672','#c9c2cd','#a62e5a'])
for c in range(3):
    phi=data['phi'][:,c,:-1]
    fig,ax=plt.subplots(figsize=(9,5))
    order=np.argsort(np.abs(phi).mean(0))[-10:]
    ax.axvline(0,color='#aaa',lw=1)
    for j,i in enumerate(order):
        x=phi[:,i]
        values=data['x'][:,i]
        colors=np.clip((values-values.min())/(np.percentile(values,98)-values.min()+1e-9),0,1)
        bins=np.clip(np.digitize(x,np.linspace(phi.min(),phi.max(),110)),0,110)
        offsets=np.zeros(len(x))
        for b in np.unique(bins):
            group=np.where(bins==b)[0]
            offsets[group]=(np.arange(len(group))-(len(group)-1)/2)*min(.065,.82/len(group))
        ax.scatter(x,j+offsets,c=colors,cmap=cmap,vmin=0,vmax=1,s=9,alpha=.65,linewidths=0)
    ax.set_yticks(range(10),features[order])
    ax.set_xlabel('Contribution to '+['Normal','Suspect','Pathological'][c]+' margin')
    fig.colorbar(ScalarMappable(cmap=cmap),ax=ax,ticks=[0,1],aspect=35).ax.set_yticklabels(['Low','High'])
    ax.spines[['top','right','left']].set_visible(False)
    fig.tight_layout()
    fig.savefig('static/swarm%d.png'%c,dpi=130)
    plt.close(fig)
n,x,y=np.array(report['reliability']).T
fig,ax=plt.subplots(figsize=(5,3.8))
ax.plot([0,1],[0,1],'--',color='#a9a2ac')
ax.plot(x,y,color='#943454')
ax.scatter(x,y,s=np.sqrt(n)*12,color='#943454')
ax.set(xlabel='Mean predicted confidence',ylabel='Fraction correct',xlim=(.3,1.03),ylim=(0,1.05))
fig.tight_layout()
fig.savefig('static/reliability.png',dpi=140)
