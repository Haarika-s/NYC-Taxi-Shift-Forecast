from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title='Shift Forecast | NYC Yellow Taxi', page_icon='🚕', layout='wide')
BASE=Path(__file__).parent/'data'
SHIFTS=['Morning (06–14)','Afternoon (14–22)','Evening (22–06)']
NAMES=dict(zip(SHIFTS,['Morning · 6 AM–2 PM','Afternoon · 2 PM–10 PM','Evening · 10 PM–6 AM']))
COLORS={SHIFTS[0]:'#3D82B7',SHIFTS[1]:'#E6A322',SHIFTS[2]:'#6558A6'}
@st.cache_data
def load():
    draws=pd.read_csv(BASE/'monte_carlo_15000_shifts.csv')
    summary=pd.read_csv(BASE/'monte_carlo_summary.csv')
    wait=pd.read_csv(BASE/'waiting_time_sensitivity_summary.csv')
    trips=pd.read_csv(BASE/'taxi_excel_historical_sample.csv')
    # Some exported spreadsheet files use mojibake for the en dash.
    trips['shift']=trips['shift'].astype(str).str.replace('‚Äì','–',regex=False).str.replace('â€“','–',regex=False)
    return draws,summary,wait,trips
D,S,W,T=load()
st.markdown('''<style>
.stApp{background:#F7F7F3;color:#20242A} .block-container{padding-top:1.5rem;max-width:1250px}
.hero{background:#F5C244;border-radius:18px;padding:22px 26px;color:#20242A;margin-bottom:20px}
.hero h1{font-size:2.3rem;margin:0;font-weight:850}.hero p{margin:5px 0 0}
[data-testid="stMetric"]{background:white;border:1px solid #E8E6DE;border-radius:14px;padding:15px}
[data-testid="stMetricLabel"]{font-weight:700} div[data-testid="stAlert"]{border-radius:12px}
</style>''',unsafe_allow_html=True)
st.markdown('<div class="hero"><div style="font-size:12px;font-weight:800;letter-spacing:2px">TEAM 7 · MONTE CARLO ANALYTICS</div><h1>🚕 Shift Forecast</h1><p>NYC Yellow Cab · Earnings intelligence · September 2025 TLC-based simulation</p></div>',unsafe_allow_html=True)

with st.sidebar:
    st.header('⚙️ Your shift')
    shift=st.selectbox('Shift',SHIFTS,format_func=lambda x:NAMES[x],index=2)
    goal=st.slider('Gross earnings goal ($)',100,800,400,25)
    expenses=st.number_input('Shift expenses ($)',min_value=0.0,value=65.0,step=5.0)
    st.divider()
    st.subheader('Waiting time scenarios')
    daytime_wait=st.slider('Baseline wait (minutes)',5,15,10,1)
    longer_nights=st.toggle('Longer waits when the city is quiet',value=True)
    extra_night=st.slider('Extra evening wait (minutes)',0,10,3,1,disabled=not longer_nights)
    st.caption('The extra evening wait is a user-selected scenario, not a separately observed nighttime wait estimate.')

# Interpolate the observed mean sensitivity results; preserve each shift's actual 5,000 simulation draws
# by scaling relative to the 10-minute baseline. This is an approximation, not a rerun of the model.
def sensitivity(shift_name,minutes,column):
    sub=W[W['shift']==shift_name].sort_values('mean_wait')
    return float(np.interp(minutes,sub.mean_wait.to_numpy(),sub[column].to_numpy()))
def adjusted_draws(shift_name):
    wait_minutes=daytime_wait+(extra_night if longer_nights and shift_name==SHIFTS[2] else 0)
    wait_minutes=min(wait_minutes,15)
    factor=sensitivity(shift_name,wait_minutes,'average_revenue')/sensitivity(shift_name,10,'average_revenue')
    subset=D[D['shift']==shift_name]
    return subset['revenue'].to_numpy()*factor,subset['trips'].to_numpy()*sensitivity(shift_name,wait_minutes,'average_trips')/sensitivity(shift_name,10,'average_trips'),wait_minutes
values,rides,actual_wait=adjusted_draws(shift)
mean=float(values.mean());net=mean-expenses;prob=float((values>=goal).mean());p5,p95=np.percentile(values,[5,95]);below300=float((values<300).mean())
cols=st.columns(4)
for c,label,val,detail in zip(cols,['Expected gross','Expected net','Gross / hour','Expected rides'],[f'${mean:,.0f}',f'${net:,.0f}',f'${mean/8:,.0f}',f'{rides.mean():.1f}'],['8-hour shift','After selected expenses','8-hour shift','Average per shift']):
    with c: st.metric(label,val,help=detail)

st.subheader('🎯 Goal and downside risk')
a,b,c,d=st.columns(4)
a.metric(f'Chance of ≥ ${goal}',f'{prob:.1%}')
b.metric('5th percentile',f'${p5:,.0f}')
c.metric('95th percentile',f'${p95:,.0f}')
d.metric('Chance below $300',f'{below300:.1%}')
if longer_nights:
    st.info(f'Nighttime wait adjustment is ON: evening uses {min(daytime_wait+extra_night,15)} minutes versus {daytime_wait} minutes for daytime. Earnings are adjusted using the team’s waiting-time sensitivity results; this is not a fresh Monte Carlo rerun.')
else:
    st.warning('Nighttime wait adjustment is OFF. Equal waiting times across shifts may overstate the evening advantage in quieter hours.')
if daytime_wait+extra_night>15 and longer_nights:
    st.warning('The uploaded sensitivity data only covers waits up to 15 minutes; the evening scenario is capped at 15 minutes rather than extrapolated.')

st.subheader('📊 Compare the three shifts')
rows=[];all_draws=[]
for sh in SHIFTS:
    v,r,w=adjusted_draws(sh)
    rows.append({'Shift':NAMES[sh],'Wait (min)':w,'Expected gross ($)':round(v.mean(),2),'Expected net ($)':round(v.mean()-expenses,2),'Average rides':round(r.mean(),1),'P(goal)':round((v>=goal).mean()*100,1),'P5 ($)':round(np.percentile(v,5),2),'P95 ($)':round(np.percentile(v,95),2)})
    all_draws.append(pd.DataFrame({'Shift':NAMES[sh],'Gross earnings ($)':v}))
comparison=pd.DataFrame(rows)
st.dataframe(comparison,hide_index=True,use_container_width=True,column_config={'P(goal)':st.column_config.NumberColumn('Goal chance (%)',format='%.1f%%')})
best=comparison.loc[comparison['Expected gross ($)'].idxmax()]
st.success(f"Highest modeled gross under current assumptions: **{best['Shift']}**, approximately **${best['Expected gross ($)']:,.0f}** per shift.")

tab1,tab2,tab3,tab4=st.tabs(['Earnings distribution','Waiting-time sensitivity','Paired historical trips','Data & methodology'])
with tab1:
    st.plotly_chart(px.histogram(pd.concat(all_draws),x='Gross earnings ($)',color='Shift',nbins=48,barmode='overlay',opacity=.58,color_discrete_sequence=list(COLORS.values()),title='Distribution of 5,000 modeled outcomes per shift (adjusted scenarios)'),use_container_width=True)
    fig=go.Figure()
    fig.add_trace(go.Histogram(x=values,nbinsx=55,marker_color='#E6A322',name='Gross'))
    fig.add_vline(x=goal,line_dash='dash',line_color='#24272D',annotation_text=f'Goal ${goal}')
    fig.update_layout(title=f'{NAMES[shift]} · Goal threshold',xaxis_title='Gross earnings ($)',yaxis_title='Simulated shifts',template='plotly_white',height=350)
    st.plotly_chart(fig,use_container_width=True)
with tab2:
    st.caption('These points are observed outputs from your team’s uploaded sensitivity summary. Lines connect 5-, 10-, and 15-minute scenarios.')
    fig=px.line(W,x='mean_wait',y='average_revenue',color='shift',markers=True,color_discrete_map=COLORS,labels={'mean_wait':'Average wait (minutes)','average_revenue':'Average gross revenue ($)','shift':'Shift'},title='Waiting time vs. average shift revenue')
    fig.update_layout(template='plotly_white',height=420)
    st.plotly_chart(fig,use_container_width=True)
    st.dataframe(W[['shift','mean_wait','average_revenue','average_trips']],hide_index=True,use_container_width=True)
    st.caption('The sensitivity CSV’s probability_below_200 field contains values above 1 at 15 minutes; those entries are not treated as valid probabilities here.')
with tab3:
    st.caption('Each row below is sampled as one paired observation: duration and fare-plus-tip remain together. Waiting time is added as a separate assumption.')
    filtered=T[T['shift']==shift].dropna(subset=['trip_duration_min','fare_plus_tip'])
    if filtered.empty:
        st.error('No matching historical trip rows were found for this shift.')
    else:
        if 'sample_seed' not in st.session_state: st.session_state.sample_seed=21
        if st.button('🎲 Resample example shift'): st.session_state.sample_seed+=1
        rng=np.random.default_rng(st.session_state.sample_seed)
        sample=[];elapsed=0.0;total=0.0
        while len(sample)<100:
            row=filtered.iloc[int(rng.integers(0,len(filtered)))];duration=float(row.trip_duration_min)
            wait=float(rng.exponential(actual_wait))
            if duration<=0 or duration+wait+elapsed>480: break
            elapsed+=duration+wait;total+=float(row.fare_plus_tip)
            sample.append({'Ride':len(sample)+1,'Wait (min)':round(wait,1),'Trip duration (min)':round(duration,1),'Fare + tip ($)':round(float(row.fare_plus_tip),2),'Cumulative gross ($)':round(total,2)})
        st.metric('Illustrative sample gross',f'${total:,.2f}')
        st.dataframe(pd.DataFrame(sample),hide_index=True,use_container_width=True)
        st.caption('Illustrative paired bootstrap with exponential waiting times. This example is not calibrated to reproduce the 5,000-shift simulation distribution and should not be interpreted as a validated forecast.')
with tab4:
    st.markdown('''**Sources included in this app**
- `monte_carlo_15000_shifts.csv`: 5,000 simulated outcomes for each of three shifts.
- `monte_carlo_summary.csv`: summary statistics from the team.
- `waiting_time_sensitivity_summary.csv`: scenario means at 5, 10, and 15 minutes.
- `taxi_excel_historical_sample.csv`: paired trip duration and fare-plus-tip observations.

**Model interpretation:** The baseline distribution uses the team's simulated shift outcomes. At alternate waits, individual outcomes are multiplied by the ratio of interpolated sensitivity means relative to 10 minutes. This preserves the baseline distribution's relative variation, but **is not equivalent to rerunning the original trip-level Monte Carlo model**. The separate paired-trip example resamples intact rows.

**Limits:** The files do not include `hourly_demand.csv`, so no measured hourly demand heatmap is shown. The data also do not verify area-specific multipliers, weather effects, or actual nighttime wait distributions. The app is educational and should not be treated as a real-world income guarantee.''')

st.download_button('⬇️ Download comparison CSV',comparison.to_csv(index=False).encode(),file_name='taxi_shift_comparison.csv',mime='text/csv')
st.caption('TEAM 7 · September 2025 NYC TLC-based analysis · Python / Streamlit / Plotly')
