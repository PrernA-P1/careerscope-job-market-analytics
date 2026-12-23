from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor, white
from analysis.matching_engine import match_jobs, skill_gap
from analysis.job_analysis import summarize
from utils.excel_handler import workbook

def report_tables(df,profile):
    matches=match_jobs(df,profile).sort_values('match_score',ascending=False).head(100)
    import pandas as pd
    profile_table=pd.DataFrame([{'field':k,'value':', '.join(v) if isinstance(v,list) else str(v)}
                                for k,v in profile.items()])
    target=df[df.job_title.isin(profile['roles'])] if profile['roles'] else df
    city_counts=df.groupby('city').size().sort_values(ascending=False)
    role_counts=df.groupby('job_title').size().sort_values(ascending=False)
    insights=pd.DataFrame([
        {'insight':'Most frequent sample city','value':str(city_counts.index[0])},
        {'insight':'Most frequent sample role','value':str(role_counts.index[0])},
        {'insight':'Recommendation','value':'Review missing skills for your target roles and compare salary ranges.'}])
    return {'Profile':profile_table,'Top matches':matches.drop(columns=['description','application_url']),
            'Skill gap':skill_gap(target,profile['skills']),'Companies':summarize(df,'company'),
            'Locations':summarize(df,'city'),'Roles':summarize(df,'job_title'),'Insights':insights}

def pdf_report(tables):
    buf=BytesIO()
    c=canvas.Canvas(buf,pagesize=A4)
    w,h=A4
    c.setFillColor(HexColor('#123A43')); c.rect(0,h-100,w,100,fill=1,stroke=0)
    c.setFillColor(white); c.setFont('Helvetica-Bold',20); c.drawString(32,h-42,'CareerScope | Career report')
    c.setFont('Helvetica',10); c.drawString(32,h-65,'Synthetic sample analysis')
    c.setFillColor(HexColor('#123A43'))
    y=h-130
    for title,rows in [('Profile',tables['Profile'].itertuples(index=False)),
                       ('Top matching postings',((r.job_title,f'{r.company} | {r.match_score:.1f}%')
                                                  for r in tables['Top matches'].head(8).itertuples())),
                       ('Missing skills',((r.skill,str(r.postings)) for r in
                         tables['Skill gap'].query("status == 'Missing'").head(6).itertuples()))]:
        c.setFont('Helvetica-Bold',12); c.drawString(32,y,title); y-=18
        for label,value in rows:
            c.setFont('Helvetica',9); c.drawString(38,y,f'{label}: {value}'[:95]); y-=14
            if y<55:
                c.showPage(); c.setFillColor(HexColor('#123A43')); y=h-40
        y-=16
    if y<90:
        c.showPage(); y=h-40
    c.setFont('Helvetica',9)
    c.drawString(32,y,'Review missing skills and compare role requirements before applying.')
    c.drawString(32,y-14,'Synthetic matches do not represent real job openings.')
    c.showPage()
    c.setFillColor(HexColor('#123A43'))
    c.setFont('Helvetica-Bold',17)
    c.drawString(32,h-45,'Market comparison')
    y=h-80
    for title,key in [('Postings by city','Locations'),('Postings by company','Companies')]:
        frame=tables[key].sort_values('postings',ascending=False).head(10)
        label='city' if key=='Locations' else 'company'
        c.setFont('Helvetica-Bold',12); c.drawString(32,y,title); y-=20
        maximum=max(frame.postings.max(),1)
        for r in frame.to_dict('records'):
            c.setFont('Helvetica',9); c.drawString(32,y,str(r[label])[:22])
            c.setFillColor(HexColor('#187D83'))
            c.rect(170,y-2,260*r['postings']/maximum,9,fill=1,stroke=0)
            c.setFillColor(HexColor('#123A43')); c.drawRightString(w-32,y,str(r['postings'])); y-=16
        y-=20
    c.setFont('Helvetica',9)
    c.drawString(32,y,'Counts describe the synthetic sample. Compare roles and locations before drawing conclusions.')
    y-=20
    average=tables['Roles'].average_salary.mean()
    c.drawString(32,y,f'Mean of role salary midpoints: INR {average:,.0f}.')
    y-=15
    c.drawString(32,y,'Review salary ranges and required skills for your preferred role.')
    c.save()
    return buf.getvalue()
