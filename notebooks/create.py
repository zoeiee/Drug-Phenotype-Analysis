
import nbformat as nb

doc = nb.v4.new_notebook()
C = nb.v4.new_code_cell
M = nb.v4.new_markdown_cell
doc.cells = [
    M("""# Morphology across matched MCF-7 treatments
The unit changes from field to well to treatment. Descriptive projections include controls and all observed compounds in this panel. They are never fed to the held-out evaluation."""),
    C("""import os, pandas as pd, numpy as np, matplotlib.pyplot as plt, seaborn as sns
from pathlib import Path
if Path.cwd().name=='notebooks': os.chdir('..')
a=pd.read_csv('data/metadata/inventory.csv')
s=pd.read_csv('data/metadata/analysis.csv')
w=pd.read_parquet('data/profiles/Vehicle_wells.parquet')
r=pd.read_parquet('data/profiles/Raw_wells.parquet')
f=pd.read_parquet('data/features/fields.parquet')
for name,d in [('Inventory',a),('Selected fields',s)]:
 print(name,d[['batch','plate','well','field','cid','tid']].nunique())
display(s.groupby('moa').agg(compounds=('cid','nunique'),treatments=('tid','nunique'),wells=('well','nunique'),fields=('field','size')))
display(pd.crosstab(w.batch,w.moa))
display(a.groupby('compound').dose.nunique().value_counts())"""),
    M(
        "## Inspect the same field across channels\nEach panel uses its own 1st to 99.8th percentile display range. Spatial coincidence is descriptive."
    ),
    C("""fig,axes=plt.subplots(1,3,figsize=(12,4))
for ax,ch in zip(axes,['DNA','Actin','Tubulin']):
 ax.imshow(plt.imread('outputs/display/'+s.field.iloc[0]+'_'+ch+'.png'),cmap='gray')
 ax.set_title(ch);ax.axis('off')
plt.show()"""),
    C("""fig,ax=plt.subplots(1,3,figsize=(13,4))
sns.histplot(data=r,x='DNA_area',hue=r.compound.eq('DMSO').map({True:'Vehicle',False:'Treated'}),ax=ax[0])
ax[0].set_xlabel('Median candidate nuclear area (px²)')
sns.boxplot(data=w,x='batch',y='Actin_edge',ax=ax[1]);ax[1].tick_params(axis='x',rotation=60)
sns.scatterplot(data=r[r.dose>0],x='dose',y='Tubulin_mean',hue='batch',legend=False,ax=ax[2])
ax[2].set(xscale='log',xlabel='Concentration (µM)',ylabel='Mean tubulin intensity (recorded units)')
plt.tight_layout();plt.show()
display(w.filter(regex='^DNA_').corr().round(2))"""),
    M("""## Experimental similarity
Pairs can share wells, so their counts do not give independent sample sizes. The cross-week check includes the repeated taxol condition. Raw cosine is sensitive to large numeric scales. Its value here differs from training-standardized cosine at evaluation."""),
    C("""display(pd.read_csv('outputs/pairs.csv'))
display(pd.read_csv('outputs/repeats.csv'))
display(pd.read_csv('outputs/phase1_metrics.csv').round(3))"""),
    M("""## Projection
PCA finds orthogonal linear combinations maximizing variance. Correlated features can dominate. UMAP emphasizes local neighborhoods. Check the variance fractions and neighborhood trustworthiness. Neither separation nor proximity in the map is held-out evidence."""),
    C("""import json
print(json.load(open('outputs/Vehicle_projection.json')))
m=pd.read_csv('outputs/Vehicle_map.csv')
for h in ['moa','batch','plate','compound','dose']:
 fig,ax=plt.subplots(1,2,figsize=(13,5))
 for j,(x,y) in enumerate([('x','y'),('u','v')]):
  sns.scatterplot(data=m,x=x,y=y,hue=h,palette='viridis' if h=='dose' else 'husl',ax=ax[j],legend=(j==1),s=30)
  ax[j].set(title=['PCA','UMAP'][j]+' by '+h+' · '+str(len(m))+' wells',xlabel=['PC1','UMAP 1'][j],ylabel=['PC2','UMAP 2'][j])
 ax[1].legend(loc='upper left',bbox_to_anchor=(1,1),fontsize=7,ncol=2)
 plt.show()"""),
]
nb.write(doc, "notebooks/01_cellular_phenotype_eda.ipynb")
