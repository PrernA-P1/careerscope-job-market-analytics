import plotly.express as px

PALETTE = ['#187D83','#53AFA2','#F1AD60','#6588C4','#A17CB9']

def style(fig, dark=False):
    return fig.update_layout(template='plotly_dark' if dark else 'plotly_white',
        colorway=PALETTE, height=360, margin=dict(l=12,r=12,t=24,b=12), legend_title_text='')

def bar(df,x,y,dark=False,color=None):
    return style(px.bar(df,x=x,y=y,color=color,color_discrete_sequence=PALETTE),dark)
