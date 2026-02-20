######### IMPORT ##########
import gc
import os
import sys
import traceback
import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
from datetime import date
from time import process_time as pt
import tempfile
import shutil

######### CSS ##########
st.set_page_config(page_title="FORI Automation", page_icon='logo2.png', layout="wide", initial_sidebar_state="collapsed", menu_items=None)
st_style = """
            <style>
                div.block-container{padding-top:0rem;}
                .main { background-color: #fdad5c; }
                #MainMenu {visibility: hidden;}
                footer {visibility: hidden;}
                header {visibility: hidden;}
                .css-1rs6os {visibility: hidden;}
                .css-17ziqus {visibility: hidden;}
                button[data-baseweb="tab"] {font-size: 20px; background-color: #fdad5c;}
                .big-font {font-size:300px !important;}
                .small-font {font-size:10px !important; padding-top:40rem;}
                .reportview-container .main .block-container{{padding-top: {padding_top}rem;}}
                /* Add your custom button styles here */
                button[data-baseweb="button"] {background-color: #4CAF50; color: white; padding: 14px 20px; margin: 8px 0; border: none; cursor: pointer; width: 1000%;}
                button[data-baseweb="button"]:hover {opacity: 0.8;}
            """
st.markdown(st_style, unsafe_allow_html=True)

######### HEADER ##########
header = st.container()

with header:
	st.title('Fori Automation')
	st.text('Data Visualization Tool')

######### MAIN ##########
def main():
    try:
        # Check if logs are uploaded first
        if not upload_logs_folder():
            return  # Exit early if logs not uploaded yet
        
        st.session_state.progress = 0
        ###SIDEBAR
        #------------------------
        st.session_state.repot_type = st.sidebar.radio('REPORT TYPE', ('VMS', 'ORDERS', 'TRACKING', 'BATTERY', 'ALARM'))
        st.sidebar.write('<p class="small-font">Version: 03.00.00.01</p>', unsafe_allow_html=True)
        
        # Add button to re-upload files
        if st.sidebar.button('Upload New Files'):
            st.session_state.logs_uploaded = False
            # Clean up temp directory
            if os.path.exists(st.session_state.temp_dir):
                shutil.rmtree(st.session_state.temp_dir)
            st.session_state.temp_dir = tempfile.mkdtemp()
            st.session_state.path = {'Logs': st.session_state.temp_dir}
            st.rerun()
            
        ###INIT
        #------------------------
        on_click = switch_init()

        ###LAYOUT
        #------------------------
        sel_tab, vis_tab, ana_tab = st.tabs(['Select','Visualization','Analysis'])
        with sel_tab:
            t_sel_tab = pt()
            #Start date and end date
            l, r = st.columns(2)
            with l:
                st.date_input(
                    label = 'Start',
                    value = st.session_state.get('start_date', st.session_state.date_list[0]),
                    min_value = st.session_state.date_list[-1],
                    max_value = st.session_state.date_list[0],
                    on_change = check_dates,
                    key = 'start_date',
                )    
            with r:
                st.date_input(
                    label = 'End',
                    value = st.session_state.get('end_date', st.session_state.date_list[0]),
                    min_value = st.session_state.get('start_date', st.session_state.date_list[0]),
                    max_value = st.session_state.date_list[0],
                    on_change = check_dates,
                    key = 'end_date',
                )

            post = st.expander('Filter Criteria', expanded=False)
            with post:
                sel_tab, all_tab = st.tabs(['Select', 'All'])
                #Dataframe at the bottom
                with all_tab:
                    st.session_state.data_filtered = st.session_state.data_master
                    ''''''''
                #tab for completely custom filters made on the fly and only saved per session
                with sel_tab:
                    for column in list(st.session_state.uniques.keys()): #monstrousity that dynamically generates multiselects and checkboxes
                        _ = st.container()
                        col = column.replace(" ", "")
                        with _:
                            l, r = st.columns((10,1))
                            with l:
                                st.multiselect(
                                    column,
                                    options = st.session_state.uniques[column],
                                    key = f'{col}_sel',
                                    on_change = update_sel_dict,
                                )
                            with r:
                                st.markdown('#')
                                st.checkbox(
                                    'blacklist',
                                    label_visibility = 'hidden',
                                    key = f'{col}_sel_bl',
                                    on_change = update_sel_bl_dict,
                                )
                    st.button('View Filters Menu', on_click = import_filtered_data)

            table = st.expander('Data Table', expanded=False)
            with table:
                with st.spinner(f'Processing.. Please Wait...'):
                    import_filtered_data()
                    st.dataframe(st.session_state.data_filtered, width = 10000)
                    st.success('Done!')
            t_sel_tab = pt() - t_sel_tab
        
        with vis_tab:
            t_vis_tab = pt()
            bar_expander = st.expander('Bar Chart')
            with bar_expander:
                l, r = st.columns(2)
                with l:
                    st.selectbox(
                        'X',
                        options = st.session_state.usecols,
                        key = 'bar_sel_x_0',
                    )
                with r:
                    st.selectbox(
                        'Y',
                        options = st.session_state.usecols,
                        key = 'bar_sel_y_0',
                    )
                # Add buttons side by side
                btn_l, btn_r = st.columns(2)
                with btn_l:
                    st.button(
                        'Plot',
                        on_click = plot_bar_0,
                        key = 'plot_bar_button_0',
                    )
                with btn_r:
                    st.button(
                        'Plot (Hide Clear)',
                        on_click = plot_bar_0_no_clear,
                        key = 'plot_bar_button_0_no_clear',
                    )
                l, r = st.columns(2)
                with l:
                    st.dataframe(st.session_state.plot_bar_table_0_0, width = 10000)
                    st.plotly_chart(st.session_state.plot_bar_0_0, use_container_width = True)
                with r:
                    st.dataframe(st.session_state.plot_bar_table_0_1, width = 10000)
                    st.plotly_chart(st.session_state.plot_bar_0_1, use_container_width = True)
            t_vis_tab = pt() - t_vis_tab

        with ana_tab:
            t_ana_tab = pt()
            anomoly_expander = st.expander('Anomoly Detection')
            with anomoly_expander:
                l, r = st.columns(2)
                with l:
                    st.selectbox(
                        'Parent',
                        list(st.session_state.uniques.keys()),
                        key = 'anomoly_parent'
                    )
                    st.number_input(
                        'Minimum Occurances',
                        0,
                        step=1,
                        key = 'anomoly_min_occ'
                    )
                with r:
                    st.selectbox(
                        'Child',
                        list(st.session_state.uniques.keys()),
                        key = 'anomoly_child'
                    )
                    st.number_input(
                        'Minimum Severity',
                        0,
                        step=1,
                        key = 'anomoly_min_sev'
                    )
                st.button(
                    'Analyze',
                    on_click = analyze_scores,
                    kwargs = {
                        'parent': st.session_state.anomoly_parent,
                        'child': st.session_state.anomoly_child,
                        'min_occ': st.session_state.anomoly_min_occ,
                        'min_sev': st.session_state.anomoly_min_sev
                    },
                )
                st.dataframe(st.session_state.data_anomoly)
            t_ana_tab = pt() - t_ana_tab

    except Exception as e:
        exception_viewer(e, 1001)

####### FUNCTIONS #######
def upload_logs_folder():
    try:
        # Initialize session state for uploaded files
        if 'logs_uploaded' not in st.session_state:
            st.session_state.logs_uploaded = False
            st.session_state.temp_dir = tempfile.mkdtemp()
            st.session_state.path = {'Logs': st.session_state.temp_dir}
        
        # Create an uploader for the logs folder
        if not st.session_state.logs_uploaded:
            st.info("Please upload your log files (CSV format) to begin.")
            uploaded_files = st.file_uploader(
                "Upload Log Files", 
                type=['csv', 'CSV'],
                accept_multiple_files=True,
                key='log_uploader'
            )
            
            if uploaded_files:
                # Save uploaded files to temp directory
                for uploaded_file in uploaded_files:
                    file_path = os.path.join(st.session_state.temp_dir, uploaded_file.name)
                    with open(file_path, 'wb') as f:
                        f.write(uploaded_file.getbuffer())
                
                st.session_state.logs_uploaded = True
                st.success(f"Successfully uploaded {len(uploaded_files)} files!")
                st.rerun()
            
            return False
        
        return True
        
    except Exception as e:
        exception_viewer(e, 1002)
        return False

def import_path():
    try:
        # For backward compatibility, but now uses temp directory
        if 'path' not in st.session_state:
            st.session_state.temp_dir = tempfile.mkdtemp()
            st.session_state.path = {'Logs': st.session_state.temp_dir}
    except Exception as e:
        exception_viewer(e, 1002)

def import_data():
    try:
        #import preset files
        st.session_state.pre_pre_sel = []
        preset = import_preset(st.session_state.pre_pre_sel)    

        #import replace files
        st.session_state.pre_rep_sel = []
        replace = import_replace(st.session_state.pre_rep_sel)

        #import dtypes
        import_dtypes()

        #get usecols
        if len(preset.columns.values.tolist()) != 0:
            st.session_state.usecols = preset.columns.values.tolist()
        else:
            st.session_state.usecols = pd.read_csv(
                fr'{st.session_state.path["Logs"]}\\{st.session_state.log_list[0]}',
                nrows = 0,
                ).columns.values.tolist()

        check_dates()

        _ = []

        # Calculate total number of files
        total_files = len(st.session_state.log_list[st.session_state.start_index:st.session_state.end_index + 1])

        if 'progress_bar' not in st.session_state:
            # If not, create it
            st.session_state.progress_bar = st.progress(0)
        i = 1

        for file in st.session_state.log_list[st.session_state.start_index:st.session_state.end_index + 1]:
                chunk_size = 500_000
                chunks = []
                for chunk in pd.read_csv(
                                            fr'{st.session_state.path["Logs"]}\\{file}',
                                            usecols=st.session_state.usecols,
                                            ##dtype=st.session_state.dtype,
                                            low_memory=False,
                                            memory_map=True,
                                            na_values=[''],
                                            engine='c', 
                                            chunksize=chunk_size):
                                            chunks.append(chunk)
                                            del chunk
                                            gc.collect()
                ch = pd.concat(chunks, axis=0)
                del chunks
                gc.collect()

                _.append(ch[::-1])
                del ch
                gc.collect()

                progress = (i) / total_files
                st.session_state.progress_bar.progress(progress)
                i= 1 + i

        data = pd.concat(_, ignore_index = True).reset_index(drop = True)
        del _
        gc.collect()

        #filter based on presets
        data = filter_preset(data, preset)

        #replace values
        data = filter_replace(data, replace)
        
        #filter based on presets again (to get values before and after replacement)???

        #save new master data
        st.session_state.data_master = data

        del data
        gc.collect()

        #Get the unique values in every column so they can be used for filters later
        st.session_state.uniques = {}
        for column in st.session_state.usecols:
            #column = col.replace(" ", "")
            if column != 'MessageTime':
                st.session_state.uniques[column] = pd.unique(st.session_state.data_master[column].dropna())
            else:
                pass

    except Exception as e:
        exception_viewer(e, 1003)
        
def import_filtered_data():
    try:
        import_data()

        data = st.session_state.data_master

        #import preset files
        st.session_state.post_pre_sel = []
        preset = import_preset(st.session_state.post_pre_sel)

        #import categories
        #category = import_category(st.session_state.post_cat_sel)

        #filter based on presets
        data = filter_preset(data, preset)

        #filter based on custom per value inputs
        for column in list(st.session_state.uniques.keys()): #for each column in the header
            #column = col.replace(" ", "")
            sel = st.session_state.sel_dict[column]
            bl = st.session_state.sel_bl_dict[column]
            if len(sel) != 0: #if anything has been selected for filtering
                if bl: #if the blacklist is true then filter accordingly
                    data = data[ ~data[column].isin(sel)]
                else:
                    data = data[ data[column].isin(sel)]

        #filter based on category
        for column in list(st.session_state.uniques.keys()): #each column in the dataframe
            #column = col.replace(" ", "")
            cat = st.session_state.cat_dict[column]
            bl = st.session_state.cat_bl_dict[column]
            if len(cat) != 0: #if the key: value of the category isn't zero
                _ = pd.unique(st.session_state.categories[ st.session_state.categories['Category'].isin(cat)]['ID']) #list of all IDs that are associated with the categories
                if bl:
                    data = data[ ~data[column].isin(_)]
                else:
                    data = data[ data[column].isin(_)]
                    pass

        st.session_state.data_filtered = data
        del data
        gc.collect()

    except Exception as e:
        exception_viewer(e, 1004)

def import_preset(list):
    try:
        preset = pd.DataFrame()
        if len(list) != 0:
            for file in list: #concat each preset file together
                _ = pd.read_csv(fr'presets\\{file}')
                preset = pd.concat([preset,_], ignore_index = True)
            for column in preset.columns.values.tolist(): #remove empty spaces and duplicates in columns for easier parsing
                #column = col.replace(" ", "")
                preset[column] = preset[column].drop_duplicates().dropna().reset_index(drop=True)
            preset.dropna(axis = 0, how = 'all', inplace = True) #drop completely blank rows
    except Exception as e:
        exception_viewer(e, 1005)
    return preset

def import_replace(list):
    try:
        replace = pd.DataFrame()
        if len(list) != 0:
            for file in list: #concat each replacer file together
                _ = pd.read_csv(fr'replacers\\{file}')
                replace = pd.concat([replace,_], ignore_index = True)
            replace.drop_duplicates(inplace = True)
    except Exception as e:
        exception_viewer(e, 1006)
    return replace

def import_dtypes():
    try:
        report_type = st.session_state.repot_type
        schema_file_name = 'dtypes_' + report_type + '.txt'
        #get dtypes
        st.session_state.dtype = pd.read_csv(
                schema_file_name,
                names = ['column','dtype'],
                index_col = ['column'],
                delimiter = ':',
                skipinitialspace = True,
                )['dtype'].transpose().to_dict()
    except Exception as e:
        exception_viewer(e, 1007)

def check_dates():
    try:
        #make sure that the start date isn't AFTER the end date
        if st.session_state.end_date < st.session_state.start_date:
            st.session_state.end_date = st.session_state.start_date

        #find the index value in log_list of the start and end dates
        startDate = st.session_state.repot_type + '_' + str(st.session_state.start_date.year) + '_' + str(st.session_state.start_date.month).zfill(2) + '_' + str(st.session_state.start_date.day).zfill(2) + '.CSV'
        endDate = st.session_state.repot_type + '_' + str(st.session_state.end_date.year) + '_' + str(st.session_state.end_date.month).zfill(2) + '_' + str(st.session_state.end_date.day).zfill(2) + '.CSV'

        # Check if the files exist in the log_list before trying to get their index
        if startDate in st.session_state.log_list and endDate in st.session_state.log_list:
            st.session_state.end_index = st.session_state.log_list.index(startDate)
            st.session_state.start_index = st.session_state.log_list.index(endDate)
        else:
            # If the exact dates don't exist, default to the first available date
            st.session_state.end_index = 0
            st.session_state.start_index = 0
            

    except Exception as e:
        exception_viewer(e, 1008)

def filter_preset(data, preset):
    try:
        if len(preset.columns.values.tolist()) != 0: #if a preset was loaded
            for column in preset.columns.values.tolist(): #for each columns in preset
                #column = col.replace(" ", "")
                if preset[column].dropna().empty != True: #if the column isn't empty, filter
                    data = data[ data[column].isin(preset[column].values.tolist()) ] #filter
    except Exception as e:
        exception_viewer(e, 1009)
    return data

def filter_replace(data, replace):
    try:
        if len(replace.columns.values.tolist()) != 0:
            for column in pd.unique(replace['Column']): #for each unique column in replacers
                #column = col.replace(" ", "")
                data[column].replace(replace[ replace['Column'] == column]['Old'].values.tolist(), replace[ replace['Column'] == column]['New'].values.tolist(),inplace = True)
    except Exception as e:
        exception_viewer(e, 1010)
    return data


def plot_bar_0():
    try:
        x_per_y = xpery(st.session_state.data_filtered[[st.session_state.bar_sel_y_0, st.session_state.bar_sel_x_0]]) #if you look at this function, don't, it's a nightmare
        x = st.session_state.bar_sel_x_0
        y = st.session_state.bar_sel_y_0
        
        st.session_state.plot_bar_table_0_0 = x_per_y #save the new dataframe to session state
        plot0 = px.bar(x_per_y.drop('Total',axis=1), title = f'{y} Per {x}')
        plot0.update_yaxes(range = [0,x_per_y['Total'].max()*1.05])
        plot0.update_layout(xaxis_title = x, yaxis_title = 'Occurances', legend_title = y)
        st.session_state.plot_bar_0_0 = plot0 #save the new plot to session state

        x_per_y = xpery(st.session_state.data_filtered[[st.session_state.bar_sel_x_0, st.session_state.bar_sel_y_0]]) #if you look at this function, don't, it's a nightmare
        x = st.session_state.bar_sel_x_0
        y = st.session_state.bar_sel_y_0
        
        st.session_state.plot_bar_table_0_1 = x_per_y #save the new dataframe to session state
        plot1 = px.bar(x_per_y.drop('Total',axis=1), title = f'{x} Per {y}')
        plot1.update_yaxes(range = [0,x_per_y['Total'].max()*1.05])
        plot1.update_layout(xaxis_title = y, yaxis_title = 'Occurances', legend_title = x)
        st.session_state.plot_bar_0_1 = plot1 #save the new plot to session state

        del x_per_y
        del x
        del y
        del plot0
        del plot1
        gc.collect()

    except Exception as e:
        exception_viewer(e, 1011)

def analyze_scores(parent, child, min_occ, min_sev):
    try:
        _ = xpery(st.session_state.data_filtered[[parent,child]])
        data_anomoly = pd.DataFrame()
        m = _.mean()
        s = _.std()
        for column in _.columns.values.tolist():
            #column = col.replace(" ", "")
            mm = m[column] #mean for the column
            ss = s[column] #std for the column
            _.where( _ > min_occ, np.NaN, inplace = True)
            _[column] = (_[column]-mm)/ss
        _.where( _ > min_sev, np.NaN, inplace = True)
        _ = _.dropna(how='all',axis=1).dropna(how='all',axis=0)
        st.session_state.data_anomoly = _

        del _
        gc.collect()
        
    except Exception as e:
        exception_viewer(e, 1012)

def analyze_scores_backup(parent, child, min_occ, min_sev):
    try:
        _ = xpery(st.session_state.data_filtered[[parent,child]])
        m = _.mean()
        s = _.std()
        for column in _.columns.values.tolist():
            #column = col.replace(" ", "")
            mm = m[column]
            ss = s[column]
            _[column] = (_[column]-mm)/ss
        _.where( _ > min_sev, np.NaN, inplace = True)
        _ = _.dropna(how='all',axis=1).dropna(how='all',axis=0)
        st.session_state.data_anomoly = _

        del _
        gc.collect()

    except Exception as e:
        exception_viewer(e, 1013)

def xpery(data):
    # this function will return an x per y of the first two columns of a dataframe, 
    # recommended that you just send a data[[x,y]] frame to reduce memory consumption and processing time
    try:
        col = data.columns.values.tolist()
        data.dropna(inplace=True)
        x_per_y = pd.DataFrame()
        x_per_y['Total'] = data[col[1]].value_counts()
        for per_x in np.sort(pd.unique(data[col[0]])):
            x_per_y[per_x] = (data[data[col[0]] == per_x])[col[1]].value_counts()

    except Exception as e:
        exception_viewer(e, 1014)
    return x_per_y

######## CALLBACK #######
def update_sel_dict():
     #this is the callback to update dynamic widgets
    report_type = st.session_state.repot_type
    try:
        if report_type == "VMS":
            st.session_state.sel_dict = {
                "MessageCode": st.session_state.MessageCode_sel,
                "MessageSeverity": st.session_state.MessageSeverity_sel, 
                "AgvNumber": st.session_state.AgvNumber_sel,
                "AgvType": st.session_state.AgvType_sel,
                "SequenceNumber": st.session_state.SequenceNumber_sel,
                "CurrentNodeNumber": st.session_state.CurrentNodeNumber_sel,
                "NextNodeNumber": st.session_state.NextNodeNumber_sel,
                "TaskTable": st.session_state.TaskTable_sel,
                "TableCommand": st.session_state.TableCommand_sel,
                "RunStateStatus": st.session_state.RunStateStatus_sel,
                "DistanceValue": st.session_state.DistanceValue_sel,
                "BatteryCharge": st.session_state.BatteryCharge_sel,
                "Mode": st.session_state.Mode_sel,
                "ErrorCode": st.session_state.ErrorCode_sel,
                "ErrorDescription": st.session_state.ErrorDescription_sel,
                "AgvZone": st.session_state.AgvZone_sel,
                "CurrentJobID": st.session_state.CurrentJobID_sel,
                "CurrentPlantID": st.session_state.CurrentPlantID_sel,
                "ExtraData": st.session_state.ExtraData_sel,
                }
            return ""
        elif report_type == "ORDERS":
            st.session_state.sel_dict = {  
                    "AgvNumber": st.session_state.AgvNumber_sel,
                    "AgvType":st.session_state.AgvType_sel,
                    "CurrentJobID": st.session_state.CurrentJobID_sel,
                    "CurrentPlantID": st.session_state.CurrentPlantID_sel,
                    "TransactionType": st.session_state.TransactionType_sel,
                    "OrderType": st.session_state.OrderType_sel,
                    "OrderPriority": st.session_state.OrderPriority_sel,
                    "Location_1": st.session_state.Location_1_sel,
                    "Location_2": st.session_state.Location_2_sel,
                    "CurrentPhase": st.session_state.CurrentPhase_sel,
                    "CurrentNodeNumber": st.session_state.CurrentNodeNumber_sel,
                    "Duration": st.session_state.Duration_sel,
                    "Creator": st.session_state.Creator_sel,
                    "TravelPath": st.session_state.TravelPath_sel, 
                }
            return ""
        elif report_type == "TRACKING": 
            st.session_state.sel_dict = {   
                    "Time": st.session_state.Time_sel,
                    "Avg Travel Amps": st.session_state.AvgTravelAmps_sel,
                    "Record ID": st.session_state.RecordID_sel,
                    "Travel Consumed": st.session_state.TravelConsumed_sel,
                    "Fault Time": st.session_state.FaultTime_sel,
                    "Travel Time": st.session_state.TravelTime_sel,
                    "Work Consumed": st.session_state.WorkConsumed_sel,     
                    "Not Auto Time": st.session_state.NotAutoTime_sel,
                    "Total Dist cm": st.session_state.TotalDistCm_sel,
                    "Volts Start": st.session_state.VoltsStart_sel,
                    "Ah Start": st.session_state.AhStart_sel,
                    "Pause Wait Time": st.session_state.PauseWaitTime_sel,
                    "SOC End": st.session_state.SOCEnd_sel,
                    "Ah End": st.session_state.AhEnd_sel,
                    "Battery Type": st.session_state.BatteryType_sel,
                    "Time Stamp": st.session_state.TimeStamp_sel,
                    "AGV ID": st.session_state.AGV_ID_sel,
                    "Avg Work Amps": st.session_state.AvgWorkAmps_sel,
                    "Table ID": st.session_state.TableID_sel,
                    "Work Time": st.session_state.WorkTime_sel,
                    "SOC Start": st.session_state.SOC_Start_sel,    
                    "Topic Name": st.session_state.TopicName_sel,
                    "Volts End": st.session_state.VoltsEnd_sel,
                    "Total Time": st.session_state.TotalTime_sel, 
                }
            return ""
        elif report_type == "BATTERY":
            st.session_state.sel_dict = {    
                    "Time": st.session_state.Time_sel,
                    "Time Since EQ": st.session_state.TimeSinceEQ_sel,
                    "Record ID": st.session_state.RecordID_sel,
                    "Discharge Time": st.session_state.DischargeTime_sel,
                    "Volts Start": st.session_state.VoltsStart_sel,
                    "Charge Node": st.session_state.ChargeNode_sel,
                    "SOC End": st.session_state.SOCEnd_sel,
                    "Drops Completed": st.session_state.DropsCompleted_sel,
                    "Time Stamp": st.session_state.TimeStamp_sel,
                    "AGV ID": st.session_state.AGV_ID_sel,
                    "SOC Start": st.session_state.SOCStart_sel,
                    "Charge Time": st.session_state.ChargeTime_sel,
                    "Topic Name": st.session_state.TopicName_sel,
                    "Volts End": st.session_state.VoltsEnd_sel,
                }
            return ""
        elif report_type == "ALARM":
            st.session_state.sel_dict = {      
                "Time": st.session_state.Time_sel,
                "Time Stamp":st.session_state.TimeStamp_sel,
                "Alarms":st.session_state.Alarms_sel,
                "Topic Name":st.session_state.TopicName_sel,
                }
            return ""
        elif report_type == "MOTION":
            st.session_state.sel_dict = {      
                }
            return ""
        elif report_type == "LAST WILL":
            st.session_state.sel_dict = {      
                }
            return ""
    except Exception as e:
        exception_viewer(e, 1015)

def update_sel_bl_dict():
    report_type = st.session_state.repot_type
    try:
        if report_type == "VMS":
            st.session_state.sel_bl_dict = {
                    "MessageCode": st.session_state.MessageCode_sel_bl,
                    "MessageSeverity": st.session_state.MessageSeverity_sel_bl,
                    "AgvNumber": st.session_state.AgvNumber_sel_bl,
                    "AgvType": st.session_state.AgvType_sel_bl,
                    "SequenceNumber": st.session_state.SequenceNumber_sel_bl,
                    "CurrentNodeNumber": st.session_state.CurrentNodeNumber_sel_bl,
                    "NextNodeNumber": st.session_state.NextNodeNumber_sel_bl,
                    "TaskTable": st.session_state.TaskTable_sel_bl,
                    "TableCommand": st.session_state.TableCommand_sel_bl,
                    "RunStateStatus": st.session_state.RunStateStatus_sel_bl,
                    "DistanceValue": st.session_state.DistanceValue_sel_bl,
                    "BatteryCharge": st.session_state.BatteryCharge_sel_bl,
                    "Mode": st.session_state.Mode_sel_bl,
                    "ErrorCode": st.session_state.ErrorCode_sel_bl,
                    "ErrorDescription": st.session_state.ErrorDescription_sel_bl,
                    "AgvZone": st.session_state.AgvZone_sel_bl,
                    "CurrentJobID": st.session_state.CurrentJobID_sel_bl,
                    "CurrentPlantID": st.session_state.CurrentPlantID_sel_bl,
                    "ExtraData": st.session_state.ExtraData_sel_bl,
            }
            return ""
        elif report_type == "ORDERS":
            st.session_state.sel_bl_dict = {   
                    "AgvNumber": st.session_state.AgvNumber_sel_bl,
                    "AgvType": st.session_state.AgvType_sel_bl,
                    "CurrentJobID": st.session_state.CurrentJobID_sel_bl,
                    "CurrentPlantID": st.session_state.CurrentPlantID_sel_bl,
                    "TransactionType": st.session_state.TransactionType_sel_bl,
                    "OrderType": st.session_state.OrderType_sel_bl,
                    "OrderPriority": st.session_state.OrderPriority_sel_bl,
                    "Location_1": st.session_state.Location_1_sel_bl,
                    "Location_2": st.session_state.Location_2_sel_bl,
                    "CurrentPhase": st.session_state.CurrentPhase_sel_bl,
                    "CurrentNodeNumber": st.session_state.CurrentNodeNumber_sel_bl,
                    "Duration": st.session_state.Duration_sel_bl,
                    "Creator": st.session_state.Creator_sel_bl,
                    "TravelPath": st.session_state.TravelPath_sel_bl,    
                }
            return ""
        elif report_type == "TRACKING":
            st.session_state.sel_bl_dict = {  
                    "Time": st.session_state.Time_sel_bl,
                    "Avg Travel Amps": st.session_state.AvgTravelAmps_sel_bl,
                    "Record ID": st.session_state.RecordID_sel_bl,
                    "Travel Consumed": st.session_state.TravelConsumed_sel_bl,
                    "Fault Time": st.session_state.FaultTime_sel_bl,
                    "Travel Time": st.session_state.TravelTime_sel_bl,
                    "Work Consumed": st.session_state.WorkConsumed_sel_bl,
                    "Not Auto Time": st.session_state.NotAutoTime_sel_bl,
                    "Total Dist cm": st.session_state.TotalDistCm_sel_bl,
                    "Volts Start": st.session_state.VoltsStart_sel_bl,
                    "Ah Start": st.session_state.AhStart_sel_bl,
                    "Pause Wait Time": st.session_state.PauseWaitTime_sel_bl,
                    "SOC End": st.session_state.SOCEnd_sel_bl,
                    "Ah End": st.session_state.AhEnd_sel_bl,
                    "Battery Type": st.session_state.BatteryType_sel_bl,
                    "Time Stamp": st.session_state.TimeStamp_sel_bl,
                    "AGV ID": st.session_state.AGV_ID_sel_bl,
                    "Avg Work Amps": st.session_state.AvgWorkAmps_sel_bl,
                    "Table ID": st.session_state.TableID_sel_bl,
                    "Work Time": st.session_state.WorkTime_sel_bl,
                    "SOC Start": st.session_state.SOC_Start_sel_bl,    
                    "Topic Name": st.session_state.TopicName_sel_bl,
                    "Volts End": st.session_state.VoltsEnd_sel_bl,
                    "Total Time": st.session_state.TotalTime_sel_bl,     
                }
            return ""
        elif report_type == "BATTERY":
            st.session_state.sel_bl_dict = {   
                    "Time": st.session_state.Time_sel_bl,
                    "Time Since EQ": st.session_state.TimeSinceEQ_sel_bl,
                    "Record ID": st.session_state.RecordID_sel_bl,
                    "Discharge Time": st.session_state.DischargeTime_sel_bl,
                    "Volts Start": st.session_state.VoltsStart_sel_bl,
                    "Charge Node": st.session_state.ChargeNode_sel_bl,
                    "SOC End": st.session_state.SOCEnd_sel_bl,
                    "Drops Completed": st.session_state.DropsCompleted_sel_bl,
                    "Time Stamp": st.session_state.TimeStamp_sel_bl,
                    "AGV ID": st.session_state.AGV_ID_sel_bl,
                    "SOC Start": st.session_state.SOCStart_sel_bl,
                    "Charge Time": st.session_state.ChargeTime_sel_bl,
                    "Topic Name": st.session_state.TopicName_sel_bl,
                    "Volts End": st.session_state.VoltsEnd_sel_bl,   
                }
            return ""
        elif report_type == "ALARM":
            st.session_state.sel_bl_dict = {
                    "Time": st.session_state.Time_sel_bl,
                    "Time Stamp": st.session_state.TimeStamp_sel_bl,
                    "Alarms": st.session_state.Alarms_sel_bl,
                    "Topic Name": st.session_state.TopicName_sel_bl,
            }
            return ""
        elif report_type == "MOTION":
            st.session_state.sel_bl_dict = {      
                }
            return ""
        elif report_type == "LAST WILL":
            st.session_state.sel_bl_dict = {      
                }
            return ""
    except Exception as e:
        exception_viewer(e, 1016)

def update_cat_dict():
    report_type = st.session_state.repot_type
    try:
        if report_type == "VMS":
            st.session_state.cat_dict = {
                    "MessageCode": st.session_state.MessageCode_cat,
                    "MessageSeverity": st.session_state.MessageSeverity_cat,
                    "AgvNumber": st.session_state.AgvNumber_cat,
                    "AgvType": st.session_state.AgvType_cat,
                    "SequenceNumber": st.session_state.SequenceNumber_cat,
                    "CurrentNodeNumber": st.session_state.CurrentNodeNumber_cat,
                    "NextNodeNumber": st.session_state.NextNodeNumber_cat,
                    "TaskTable": st.session_state.TaskTable_cat,
                    "TableCommand": st.session_state.TableCommand_cat,
                    "RunStateStatus": st.session_state.RunStateStatus_cat,
                    "DistanceValue": st.session_state.DistanceValue_cat,
                    "BatteryCharge": st.session_state.BatteryCharge_cat,
                    "Mode": st.session_state.Mode_cat,
                    "ErrorCode": st.session_state.ErrorCode_cat,
                    "ErrorDescription": st.session_state.ErrorDescription_cat,
                    "AgvZone": st.session_state.AgvZone_cat,
                    "CurrentJobID": st.session_state.CurrentJobID_cat,
                    "CurrentPlantID": st.session_state.CurrentPlantID_cat,
                    "ExtraData": st.session_state.ExtraData_cat,
            }
            return ""
        elif report_type == "ORDERS":
            st.session_state.cat_dict = {  
                    "AgvNumber": st.session_state.AgvNumber_cat,
                    "AgvType": st.session_state.AgvType_cat,
                    "CurrentJobID": st.session_state.CurrentJobID_cat,
                    "CurrentPlantID": st.session_state.CurrentPlantID_cat,
                    "TransactionType": st.session_state.TransactionType_cat,
                    "OrderType": st.session_state.OrderType_cat,
                    "OrderPriority": st.session_state.OrderPriority_cat,
                    "Location_1": st.session_state.Location_1_cat,
                    "Location_2": st.session_state.Location_2_cat,
                    "CurrentPhase": st.session_state.CurrentPhase_cat,
                    "CurrentNodeNumber": st.session_state.CurrentNodeNumber_cat,
                    "Duration": st.session_state.Duration_cat,
                    "Creator": st.session_state.Creator_cat,
                    "TravelPath": st.session_state.TravelPath_cat,     
                }
            return ""
        elif report_type == "TRACKING":
            st.session_state.cat_dict = {   
                    "Time": st.session_state.Time_cat,
                    "Avg Travel Amps": st.session_state.AvgTravelAmps_cat,
                    "Record ID": st.session_state.RecordID_cat,
                    "Travel Consumed": st.session_state.TravelConsumed_cat,
                    "Fault Time": st.session_state.FaultTime_cat,
                    "Travel Time": st.session_state.TravelTime_cat,
                    "Work Consumed": st.session_state.WorkConsumed_cat,
                    "Not Auto Time": st.session_state.NotAutoTime_cat,
                    "Total Dist cm": st.session_state.TotalDistCm_cat,
                    "Volts Start": st.session_state.VoltsStart_cat,
                    "Ah Start": st.session_state.AhStart_cat,
                    "Pause Wait Time": st.session_state.PauseWaitTime_cat,
                    "SOC End": st.session_state.SOCEnd_cat,
                    "Ah End": st.session_state.AhEnd_cat,
                    "Battery Type": st.session_state.BatteryType_cat,
                    "Time Stamp": st.session_state.TimeStamp_cat,
                    "AGV ID": st.session_state.AGV_ID_cat,
                    "Avg Work Amps": st.session_state.AvgWorkAmps_cat,
                    "Table ID": st.session_state.TableID_cat,
                    "Work Time": st.session_state.WorkTime_cat,
                    "SOC Start": st.session_state.SOC_Start_cat,    
                    "Topic Name": st.session_state.TopicName_cat,
                    "Volts End": st.session_state.VoltsEnd_cat,
                    "Total Time": st.session_state.TotalTime_cat,    
                }
            return ""
        elif report_type == "BATTERY":
            st.session_state.cat_dict = { 
                    "Time": st.session_state.Time_cat,
                    "Time Since EQ": st.session_state.TimeSinceEQ_cat,
                    "Record ID": st.session_state.RecordID_cat,
                    "Discharge Time": st.session_state.DischargeTime_cat,
                    "Volts Start": st.session_state.VoltsStart_cat,
                    "Charge Node": st.session_state.ChargeNode_cat,
                    "SOC End": st.session_state.SOCEnd_cat,
                    "Drops Completed": st.session_state.DropsCompleted_cat,
                    "Time Stamp": st.session_state.TimeStamp_cat,
                    "AGV ID": st.session_state.AGV_ID_cat,
                    "SOC Start": st.session_state.SOCStart_cat,
                    "Charge Time": st.session_state.ChargeTime_cat,
                    "Topic Name": st.session_state.TopicName_cat,
                    "Volts End": st.session_state.VoltsEnd_cat,     
                }
            return ""
        elif report_type == "ALARM":
            st.session_state.cat_dict = {
                    "Time": st.session_state.Time_cat,
                    "Time Stamp": st.session_state.TimeStamp_cat,
                    "Alarms": st.session_state.Alarms_cat,
                    "Topic Name": st.session_state.TopicName_cat,
            }
            return ""
        elif report_type == "MOTION":
            st.session_state.cat_dict = {      
                }
            return ""
        elif report_type == "LAST WILL":
            st.session_state.cat_dict = {      
                }
            return ""
    except Exception as e:
        exception_viewer(e, 1017)

def update_cat_bl_dict():
    report_type = st.session_state.repot_type
    try:
        if report_type == "VMS":
            st.session_state.cat_bl_dict = {
                    "MessageCode": st.session_state.MessageCode_cat_bl,
                    "MessageSeverity": st.session_state.MessageSeverity_cat_bl,
                    "AgvNumber": st.session_state.AgvNumber_cat_bl,
                    "AgvType": st.session_state.AgvType_cat_bl,
                    "SequenceNumber": st.session_state.SequenceNumber_cat_bl,
                    "CurrentNodeNumber": st.session_state.CurrentNodeNumber_cat_bl,
                    "NextNodeNumber": st.session_state.NextNodeNumber_cat_bl,
                    "TaskTable": st.session_state.TaskTable_cat_bl,
                    "TableCommand": st.session_state.TableCommand_cat_bl,
                    "RunStateStatus": st.session_state.RunStateStatus_cat_bl,
                    "DistanceValue": st.session_state.DistanceValue_cat_bl,
                    "BatteryCharge": st.session_state.BatteryCharge_cat_bl,
                    "Mode": st.session_state.Mode_cat_bl,
                    "ErrorCode": st.session_state.ErrorCode_cat_bl,
                    "ErrorDescription": st.session_state.ErrorDescription_cat_bl,
                    "AgvZone": st.session_state.AgvZone_cat_bl,
                    "CurrentJobID": st.session_state.CurrentJobID_cat_bl,
                    "CurrentPlantID": st.session_state.CurrentPlantID_cat_bl,
                    "ExtraData": st.session_state.ExtraData_cat_bl,
            }
            return ""
        elif report_type == "ORDERS":
            st.session_state.cat_bl_dict = {    
                    "AgvNumber": st.session_state.AgvNumber_cat_bl,
                    "AgvType": st.session_state.AgvType_cat_bl,
                    "CurrentJobID": st.session_state.CurrentJobID_cat_bl,
                    "CurrentPlantID": st.session_state.CurrentPlantID_cat_bl,
                    "TransactionType": st.session_state.TransactionType_cat_bl,
                    "OrderType": st.session_state.OrderType_cat_bl,
                    "OrderPriority": st.session_state.OrderPriority_cat_bl,
                    "Location_1": st.session_state.Location_1_cat_bl,
                    "Location_2": st.session_state.Location_2_cat_bl,
                    "CurrentPhase": st.session_state.CurrentPhase_cat_bl,
                    "CurrentNodeNumber": st.session_state.CurrentNodeNumber_cat_bl,
                    "Duration": st.session_state.Duration_cat_bl,
                    "Creator": st.session_state.Creator_cat_bl,
                    "TravelPath": st.session_state.TravelPath_cat_bl,   
            }
            return ""
        elif report_type == "TRACKING":
            st.session_state.cat_bl_dict = {  
                    "Time": st.session_state.Time_cat_bl,
                    "Avg Travel Amps": st.session_state.AvgTravelAmps_cat_bl,
                    "Record ID": st.session_state.RecordID_cat_bl,
                    "Travel Consumed": st.session_state.TravelConsumed_cat_bl,
                    "Fault Time": st.session_state.FaultTime_cat_bl,
                    "Travel Time": st.session_state.TravelTime_cat_bl,
                    "Work Consumed": st.session_state.WorkConsumed_cat_bl,
                    "Not Auto Time": st.session_state.NotAutoTime_cat_bl,
                    "Total Dist cm": st.session_state.TotalDistCm_cat_bl,
                    "Volts Start": st.session_state.VoltsStart_cat_bl,
                    "Ah Start": st.session_state.AhStart_cat_bl,
                    "Pause Wait Time": st.session_state.PauseWaitTime_cat_bl,
                    "SOC End": st.session_state.SOCEnd_cat_bl,
                    "Ah End": st.session_state.AhEnd_cat_bl,
                    "Battery Type": st.session_state.BatteryType_cat_bl,
                    "Time Stamp": st.session_state.TimeStamp_cat_bl,
                    "AGV ID": st.session_state.AGV_ID_cat_bl,
                    "Avg Work Amps": st.session_state.AvgWorkAmps_cat_bl,
                    "Table ID": st.session_state.TableID_cat_bl,
                    "Work Time": st.session_state.WorkTime_cat_bl,
                    "SOC Start": st.session_state.SOC_Start_cat_bl,    
                    "Topic Name": st.session_state.TopicName_cat_bl,
                    "Volts End": st.session_state.VoltsEnd_cat_bl,
                    "Total Time": st.session_state.TotalTime_cat_bl,     
                }
            return ""
        elif report_type == "BATTERY":
            st.session_state.cat_bl_dict = {  
                    "Time": st.session_state.Time_cat_bl,
                    "Time Since EQ": st.session_state.TimeSinceEQ_cat_bl,
                    "Record ID": st.session_state.RecordID_cat_bl,
                    "Discharge Time": st.session_state.DischargeTime_cat_bl,
                    "Volts Start": st.session_state.VoltsStart_cat_bl,
                    "Charge Node": st.session_state.ChargeNode_cat_bl,
                    "SOC End": st.session_state.SOCEnd_cat_bl,
                    "Drops Completed": st.session_state.DropsCompleted_cat_bl,
                    "Time Stamp": st.session_state.TimeStamp_cat_bl,
                    "AGV ID": st.session_state.AGV_ID_cat_bl,
                    "SOC Start": st.session_state.SOCStart_cat_bl,
                    "Charge Time": st.session_state.ChargeTime_cat_bl,
                    "Topic Name": st.session_state.TopicName_cat_bl,
                    "Volts End": st.session_state.VoltsEnd_cat_bl,    
            }
            return ""
        elif report_type == "ALARM":
            st.session_state.cat_bl_dict = {
                    "Time": st.session_state.Time_cat_bl,
                    "Time Stamp": st.session_state.TimeStamp_cat_bl,
                    "Alarms": st.session_state.Alarms_cat_bl,
                    "Topic Name": st.session_state.TopicName_cat_bl,
            }
            return ""
        elif report_type == "MOTION":
            st.session_state.cat_bl_dict = {      
            }
            return ""
        elif report_type == "LAST WILL":
            st.session_state.cat_bl_dict = {      
            }
            return ""
    except Exception as e:
        exception_viewer(e, 1018)

######### INIT ITEMS #########
def do_vms():
     try:
        # Check if Logs directory exists and has files
        if not os.path.exists(st.session_state.path['Logs']):
            st.warning("No log files found. Please upload files first.")
            return
            
        log_files = os.listdir(st.session_state.path['Logs'])
        if not log_files:
            st.warning("No log files found. Please upload files first.")
            return
            
        _ = pd.Series(log_files)
        st.session_state.log_list = _[ _.str.contains('VMS') & _.str.endswith('.CSV') ].values.tolist()[::-1]

        # If no VMS files found, show warning
        if not st.session_state.log_list:
            st.warning("No VMS log files found. Please ensure your files follow the naming convention: VMS_YYYY_MM_DD.CSV")
            return

        st.session_state.preset_list = os.listdir('presets') if os.path.exists('presets') else []
        st.session_state.categories_list = os.listdir('categories') if os.path.exists('categories') else []
        st.session_state.replacer_list = os.listdir('replacers') if os.path.exists('replacers') else []

        #get categories
        _ = []
        for file in st.session_state.categories_list:
            _.append(pd.read_csv(f'categories\\{file}'))

        #this is a full list of every defined category
        st.session_state.categories = pd.concat(_, ignore_index = True,).reset_index(drop = True).drop_duplicates() if _ else pd.DataFrame()

        #generate date ranges from log_list and initialize date_list start and end indexes to 0
        st.session_state.date_list = []
        for file in st.session_state.log_list:
            try:
                # Extract date from filename: VMS_YYYY_MM_DD.CSV
                st.session_state.date_list.append(date(int(file[4:8]), int(file[9:11]), int(file[12:14])))
            except (ValueError, IndexError):
                # Skip files that don't match the expected format
                continue

        # If no valid dates found, create a default date
        if not st.session_state.date_list:
            st.session_state.date_list = [date.today()]

        if 'data_master' in st.session_state:
            del st.session_state.data_master
        st.session_state.data_master = pd.DataFrame()
        if 'data_filtered' in st.session_state:
            del st.session_state.data_filtered
        st.session_state.data_filtered = pd.DataFrame()

        #this part ONLY runs when the app is first started
        if 'do_vms' not in st.session_state:
            st.session_state.do_vms = True

            #This section is necessary to be able to dynamically access session data since the exec function isn't accessible in streamlit
            st.session_state.MessageCode_sel = []
            st.session_state.MessageCode_sel_bl = []
            st.session_state.MessageCode_cat = []
            st.session_state.MessageCode_cat_bl = []
            st.session_state.MessageSeverity_sel = []
            st.session_state.MessageSeverity_sel_bl = []
            st.session_state.MessageSeverity_cat = []
            st.session_state.MessageSeverity_cat_bl = []
            st.session_state.AgvNumber_sel = []
            st.session_state.AgvNumber_sel_bl = []
            st.session_state.AgvNumber_cat = []
            st.session_state.AgvNumber_cat_bl = []
            st.session_state.AgvType_sel = []
            st.session_state.AgvType_sel_bl = []
            st.session_state.AgvType_cat = []
            st.session_state.AgvType_cat_bl = []
            st.session_state.SequenceNumber_sel = []
            st.session_state.SequenceNumber_sel_bl = []
            st.session_state.SequenceNumber_cat = []
            st.session_state.SequenceNumber_cat_bl = []
            st.session_state.CurrentNodeNumber_sel = []
            st.session_state.CurrentNodeNumber_sel_bl = []
            st.session_state.CurrentNodeNumber_cat = []
            st.session_state.CurrentNodeNumber_cat_bl = []
            st.session_state.NextNodeNumber_sel = []
            st.session_state.NextNodeNumber_sel_bl = []
            st.session_state.NextNodeNumber_cat = []
            st.session_state.NextNodeNumber_cat_bl = []
            st.session_state.TaskTable_sel = []
            st.session_state.TaskTable_sel_bl = []
            st.session_state.TaskTable_cat = []
            st.session_state.TaskTable_cat_bl = []
            st.session_state.TableCommand_sel = []
            st.session_state.TableCommand_sel_bl = []
            st.session_state.TableCommand_cat = []
            st.session_state.TableCommand_cat_bl = []
            st.session_state.RunStateStatus_sel = []
            st.session_state.RunStateStatus_sel_bl = []
            st.session_state.RunStateStatus_cat = []
            st.session_state.RunStateStatus_cat_bl = []
            st.session_state.DistanceValue_sel = []
            st.session_state.DistanceValue_sel_bl = []
            st.session_state.DistanceValue_cat = []
            st.session_state.DistanceValue_cat_bl = []
            st.session_state.BatteryCharge_sel = []
            st.session_state.BatteryCharge_sel_bl = []
            st.session_state.BatteryCharge_cat = []
            st.session_state.BatteryCharge_cat_bl = []
            st.session_state.Mode_sel = []
            st.session_state.Mode_sel_bl = []
            st.session_state.Mode_cat = []
            st.session_state.Mode_cat_bl = []
            st.session_state.ErrorCode_sel = []
            st.session_state.ErrorCode_sel_bl = []
            st.session_state.ErrorCode_cat = []
            st.session_state.ErrorCode_cat_bl = []
            st.session_state.ErrorDescription_sel = []
            st.session_state.ErrorDescription_sel_bl = []
            st.session_state.ErrorDescription_cat = []
            st.session_state.ErrorDescription_cat_bl = []
            st.session_state.AgvZone_sel = []
            st.session_state.AgvZone_sel_bl = []
            st.session_state.AgvZone_cat = []
            st.session_state.AgvZone_cat_bl = []
            st.session_state.CurrentJobID_sel = []
            st.session_state.CurrentJobID_sel_bl = []
            st.session_state.CurrentJobID_cat = []
            st.session_state.CurrentJobID_cat_bl = []
            st.session_state.CurrentPlantID_sel = []
            st.session_state.CurrentPlantID_sel_bl = []
            st.session_state.CurrentPlantID_cat = []
            st.session_state.CurrentPlantID_cat_bl = []
            st.session_state.ExtraData_sel = []
            st.session_state.ExtraData_sel_bl = []
            st.session_state.ExtraData_cat = []
            st.session_state.ExtraData_cat_bl = []

            st.session_state.usecols = []
            st.session_state.uniques = {}

            #plots
            st.session_state.plot_bar_0_0 = px.bar([[0],[0]])
            st.session_state.plot_bar_table_0_0 = pd.DataFrame()
            st.session_state.plot_bar_0_1 = px.bar([[0],[0]])
            st.session_state.plot_bar_table_0_1 = pd.DataFrame()

            #anomoly
            st.session_state.data_anomoly = pd.DataFrame()

        # Initialize dates only if not already set by widget
        #if 'start_date' not in st.session_state:
            #st.session_state.start_date = st.session_state.date_list[0]
        #if 'end_date' not in st.session_state:
            #st.session_state.end_date = st.session_state.date_list[0]

     except Exception as e:
         exception_viewer(e, 1019)

def do_orders():
     try:
        # Check if Logs directory exists and has files
        if not os.path.exists(st.session_state.path['Logs']):
            st.warning("No log files found. Please upload files first.")
            return
            
        log_files = os.listdir(st.session_state.path['Logs'])
        if not log_files:
            st.warning("No log files found. Please upload files first.")
            return
            
        _ = pd.Series(log_files)
        st.session_state.log_list = _[ _.str.contains('ORDERS') ].values.tolist()[::-1]

        if not st.session_state.log_list:
            st.warning("No ORDERS log files found.")
            return

        st.session_state.preset_list = os.listdir('presets') if os.path.exists('presets') else []
        st.session_state.categories_list = os.listdir('categories') if os.path.exists('categories') else []
        st.session_state.replacer_list = os.listdir('replacers') if os.path.exists('replacers') else []

        #get categories
        _ = []
        if st.session_state.categories_list:
            for file in st.session_state.categories_list:
                _.append(pd.read_csv(f'categories\\{file}'))

        #This is a full list of every defined category
        st.session_state.categories = pd.concat(_, ignore_index = True,).reset_index(drop = True).drop_duplicates() if _ else pd.DataFrame()

        #Generate date ranges from log_list and initialize date_list start and end indexes to 0
        st.session_state.date_list = []
        for _ in range(len(st.session_state.log_list)):
            _ = st.session_state.log_list[_]        
            st.session_state.date_list.append(date(int(_[7:11]),int(_[12:14]),int(_[15:17])))

        #Make blank frames, lists, and dictionaries for scaling later
        st.session_state.data_master = pd.DataFrame()
        st.session_state.data_filtered = pd.DataFrame()

        #This part ONLY runs when the app is first started
        if 'do_orders' not in st.session_state:
            st.session_state.do_orders = True

            #This section is necessary to be able to dynamically access session data since the exec function isn't accessible in streamlit
            st.session_state.AgvNumber_sel = []
            st.session_state.AgvType_sel  = []
            st.session_state.CurrentJobID_sel  = []
            st.session_state.CurrentPlantID_sel  = []
            st.session_state.TransactionType_sel  = []
            st.session_state.OrderType_sel  = []
            st.session_state.OrderPriority_sel  = []
            st.session_state.Location_1_sel  = []
            st.session_state.Location_2_sel = []
            st.session_state.CurrentPhase_sel  = []
            st.session_state.CurrentNodeNumber_sel = []
            st.session_state.Duration_sel = []
            st.session_state.Creator_sel = []
            st.session_state.TravelPath_sel  = []

            st.session_state.AgvNumber_sel_bl = []
            st.session_state.AgvType_sel_bl  = []
            st.session_state.CurrentJobID_sel_bl  = []
            st.session_state.CurrentPlantID_sel_bl = []
            st.session_state.TransactionType_sel_bl  = []
            st.session_state.OrderType_sel_bl  = []
            st.session_state.OrderPriority_sel_bl  = []
            st.session_state.Location_1_sel_bl  = []
            st.session_state.Location_2_sel_bl = []
            st.session_state.CurrentPhase_sel_bl  = []
            st.session_state.CurrentNodeNumber_sel_bl = []
            st.session_state.Duration_sel_bl = []
            st.session_state.Creator_sel_bl = []
            st.session_state.TravelPath_sel_bl  = []

            st.session_state.AgvNumber_cat = []
            st.session_state.AgvType_cat  = []
            st.session_state.CurrentJobID_cat  = []
            st.session_state.CurrentPlantID_cat  = []
            st.session_state.TransactionType_cat  = []
            st.session_state.OrderType_cat  = []
            st.session_state.OrderPriority_cat  = []
            st.session_state.Location_1_cat  = []
            st.session_state.Location_2_cat = []
            st.session_state.CurrentPhase_cat  = []
            st.session_state.CurrentNodeNumber_cat = []
            st.session_state.Duration_cat = []
            st.session_state.Creator_cat = []
            st.session_state.TravelPath_cat  = []

            st.session_state.AgvNumber_cat_bl = []
            st.session_state.AgvType_cat_bl  = []
            st.session_state.CurrentJobID_cat_bl  = []
            st.session_state.CurrentPlantID_cat_bl = []
            st.session_state.TransactionType_cat_bl  = []
            st.session_state.OrderType_cat_bl  = []
            st.session_state.OrderPriority_cat_bl  = []
            st.session_state.Location_1_cat_bl  = []
            st.session_state.Location_2_cat_bl = []
            st.session_state.CurrentPhase_cat_bl  = []
            st.session_state.CurrentNodeNumber_cat_bl = []
            st.session_state.Duration_cat_bl = []
            st.session_state.Creator_cat_bl = []
            st.session_state.TravelPath_cat_bl  = []

            #st.session_state.start_date = st.session_state.date_list[0]
            #st.session_state.end_date = st.session_state.date_list[0]

            st.session_state.uniques = {}
            st.session_state.usecols = []

            #Plots
            st.session_state.plot_bar_0_0 = px.bar([[0],[0]])
            st.session_state.plot_bar_table_0_0 = pd.DataFrame()
            st.session_state.plot_bar_0_1 = px.bar([[0],[0]])
            st.session_state.plot_bar_table_0_1 = pd.DataFrame()

            #anomoly
            st.session_state.data_anomoly = pd.DataFrame()

     except Exception as e:
         exception_viewer(e, 1020)

def do_tracking():
     try:
        # Check if Logs directory exists and has files
        if not os.path.exists(st.session_state.path['Logs']):
            st.warning("No log files found. Please upload files first.")
            return
            
        log_files = os.listdir(st.session_state.path['Logs'])
        if not log_files:
            st.warning("No log files found. Please upload files first.")
            return
            
        _ = pd.Series(log_files)
        st.session_state.log_list = _[ _.str.contains('TRACKING') ].values.tolist()[::-1]

        if not st.session_state.log_list:
            st.warning("No TRACKING log files found.")
            return

        st.session_state.preset_list = os.listdir('presets') if os.path.exists('presets') else []
        st.session_state.categories_list = os.listdir('categories') if os.path.exists('categories') else []
        st.session_state.replacer_list = os.listdir('replacers') if os.path.exists('replacers') else []

        #Get categories
        _ = []
        if st.session_state.categories_list:
            for file in st.session_state.categories_list:
                _.append(pd.read_csv(f'categories\\{file}'))

        #This is a full list of every defined category
        st.session_state.categories = pd.concat(_, ignore_index = True,).reset_index(drop = True).drop_duplicates() if _ else pd.DataFrame()

        #Generate date ranges from log_list and initialize date_list start and end indexes to 0
        st.session_state.date_list = []
        for _ in range(len(st.session_state.log_list)):
            _ = st.session_state.log_list[_]        
            st.session_state.date_list.append(date(int(_[9:13]),int(_[14:16]),int(_[17:19])))

        #Make blank frames, lists, and dictionaries for scaling later
        st.session_state.data_master = pd.DataFrame()
        st.session_state.data_filtered = pd.DataFrame()

        #This part ONLY runs when the app is first started
        if 'do_tracking' not in st.session_state: 
            st.session_state.do_tracking = True

            #This section is necessary to be able to dynamically access session data since the exec function isn't accessible in streamlit
            st.session_state.Time_sel = []
            st.session_state.AvgTravelAmps_sel = []
            st.session_state.RecordID_sel = []
            st.session_state.TravelConsumed_sel = []
            st.session_state.FaultTime_sel = []
            st.session_state.TravelTime_sel = []
            st.session_state.WorkConsumed_sel = []
            st.session_state.NotAutoTime_sel = []
            st.session_state.TotalDistCm_sel = []
            st.session_state.VoltsStart_sel = []
            st.session_state.AhStart_sel = []
            st.session_state.PauseWaitTime_sel = []
            st.session_state.SOCEnd_sel = []
            st.session_state.AhEnd_sel = []
            st.session_state.BatteryType_sel = []
            st.session_state.TimeStamp_sel = []
            st.session_state.AGV_ID_sel = []
            st.session_state.AvgWorkAmps_sel = []
            st.session_state.TableID_sel = []
            st.session_state.WorkTime_sel = []
            st.session_state.SOC_Start_sel = []
            st.session_state.TopicName_sel = []
            st.session_state.VoltsEnd_sel = []
            st.session_state.TotalTime_sel = []

            st.session_state.Time_sel_bl = []
            st.session_state.AvgTravelAmps_sel_bl = []
            st.session_state.RecordID_sel_bl = []
            st.session_state.TravelConsumed_sel_bl = []
            st.session_state.FaultTime_sel_bl = []
            st.session_state.TravelTime_sel_bl = []
            st.session_state.WorkConsumed_sel_bl = []
            st.session_state.NotAutoTime_sel_bl = []
            st.session_state.TotalDistCm_sel_bl = []
            st.session_state.VoltsStart_sel_bl = []
            st.session_state.AhStart_sel_bl = []
            st.session_state.PauseWaitTime_sel_bl = []
            st.session_state.SOCEnd_sel_bl = []
            st.session_state.AhEnd_sel_bl = []
            st.session_state.BatteryType_sel_bl = []
            st.session_state.TimeStamp_sel_bl = []
            st.session_state.AGV_ID_sel_bl = []
            st.session_state.AvgWorkAmps_sel_bl = []
            st.session_state.TableID_sel_bl = []
            st.session_state.WorkTime_sel_bl = []
            st.session_state.SOC_Start_sel_bl = []
            st.session_state.TopicName_sel_bl = []
            st.session_state.VoltsEnd_sel_bl = []
            st.session_state.TotalTime_sel_bl = []

            st.session_state.Time_cat = []
            st.session_state.AvgTravelAmps_cat = []
            st.session_state.RecordID_cat = []
            st.session_state.TravelConsumed_cat = []
            st.session_state.FaultTime_cat = []
            st.session_state.TravelTime_cat = []
            st.session_state.WorkConsumed_cat = []
            st.session_state.NotAutoTime_cat = []
            st.session_state.TotalDistCm_cat = []
            st.session_state.VoltsStart_cat = []
            st.session_state.AhStart_cat = []
            st.session_state.PauseWaitTime_cat = []
            st.session_state.SOCEnd_cat = []
            st.session_state.AhEnd_cat = []
            st.session_state.BatteryType_cat = []
            st.session_state.TimeStamp_cat = []
            st.session_state.AGV_ID_cat = []
            st.session_state.AvgWorkAmps_cat = []
            st.session_state.TableID_cat = []
            st.session_state.WorkTime_cat = []
            st.session_state.SOC_Start_cat = []
            st.session_state.TopicName_cat = []
            st.session_state.VoltsEnd_cat = []
            st.session_state.TotalTime_cat = []

            st.session_state.Time_cat_bl = []
            st.session_state.AvgTravelAmps_cat_bl = []
            st.session_state.RecordID_cat_bl = []
            st.session_state.TravelConsumed_cat_bl = []
            st.session_state.FaultTime_cat_bl = []
            st.session_state.TravelTime_cat_bl = []
            st.session_state.WorkConsumed_cat_bl = []
            st.session_state.NotAutoTime_cat_bl = []
            st.session_state.TotalDistCm_cat_bl = []
            st.session_state.VoltsStart_cat_bl = []
            st.session_state.AhStart_cat_bl = []
            st.session_state.PauseWaitTime_cat_bl = []
            st.session_state.SOCEnd_cat_bl = []
            st.session_state.AhEnd_cat_bl = []
            st.session_state.BatteryType_cat_bl = []
            st.session_state.TimeStamp_cat_bl = []
            st.session_state.AGV_ID_cat_bl = []
            st.session_state.AvgWorkAmps_cat_bl = []
            st.session_state.TableID_cat_bl = []
            st.session_state.WorkTime_cat_bl = []
            st.session_state.SOC_Start_cat_bl = []
            st.session_state.TopicName_cat_bl = []
            st.session_state.VoltsEnd_cat_bl = []
            st.session_state.TotalTime_cat_bl = []

            #st.session_state.start_date = st.session_state.date_list[0]
            #st.session_state.end_date = st.session_state.date_list[0]

            st.session_state.uniques = {}
            st.session_state.usecols = []

            #Plots
            st.session_state.plot_bar_0_0 = px.bar([[0],[0]])
            st.session_state.plot_bar_table_0_0 = pd.DataFrame()
            st.session_state.plot_bar_0_1 = px.bar([[0],[0]])
            st.session_state.plot_bar_table_0_1 = pd.DataFrame()

            #anomoly
            st.session_state.data_anomoly = pd.DataFrame()

     except Exception as e:
         exception_viewer(e, 1021)

def do_battery():
     try:
        # Check if Logs directory exists and has files
        if not os.path.exists(st.session_state.path['Logs']):
            st.warning("No log files found. Please upload files first.")
            return
            
        log_files = os.listdir(st.session_state.path['Logs'])
        if not log_files:
            st.warning("No log files found. Please upload files first.")
            return
            
        _ = pd.Series(log_files)
        st.session_state.log_list = _[ _.str.contains('BATTERY') ].values.tolist()[::-1]

        if not st.session_state.log_list:
            st.warning("No BATTERY log files found.")
            return

        st.session_state.preset_list = os.listdir('presets') if os.path.exists('presets') else []
        st.session_state.categories_list = os.listdir('categories') if os.path.exists('categories') else []
        st.session_state.replacer_list = os.listdir('replacers') if os.path.exists('replacers') else []

        #Get categories
        _ = []
        if st.session_state.categories_list:
            for file in st.session_state.categories_list:
                _.append(pd.read_csv(f'categories\\{file}'))

        #This is a full list of every defined category
        st.session_state.categories = pd.concat(_, ignore_index = True,).reset_index(drop = True).drop_duplicates() if _ else pd.DataFrame()

        #Generate date ranges from log_list and initialize date_list start and end indexes to 0
        st.session_state.date_list = []
        for _ in range(len(st.session_state.log_list)):
            _ = st.session_state.log_list[_]        
            st.session_state.date_list.append(date(int(_[8:12]),int(_[13:15]),int(_[16:18])))

        #Make blank frames, lists, and dictionaries for scaling later
        st.session_state.data_master = pd.DataFrame()
        st.session_state.data_filtered = pd.DataFrame()

        #This part ONLY runs when the app is first started
        if 'do_battery' not in st.session_state:
            st.session_state.do_battery = True

            #This section is necessary to be able to dynamically access session data since the exec function isn't accessible in streamlit
            st.session_state.Time_sel  = []
            st.session_state.TimeSinceEQ_sel  = []
            st.session_state.RecordID_sel  = []
            st.session_state.DischargeTime_sel  = []
            st.session_state.VoltsStart_sel  = []
            st.session_state.ChargeNode_sel  = []
            st.session_state.SOCEnd_sel  = []
            st.session_state.DropsCompleted_sel = []
            st.session_state.TimeStamp_sel  = []
            st.session_state.AGV_ID_sel  = []
            st.session_state.SOCStart_sel  = []
            st.session_state.ChargeTime_sel  = []
            st.session_state.TopicName_sel  = []
            st.session_state.VoltsEnd_sel  = []

            st.session_state.Time_sel_bl  = []
            st.session_state.TimeSinceEQ_sel_bl  = []
            st.session_state.RecordID_sel_bl  = []
            st.session_state.DischargeTime_sel_bl  = []
            st.session_state.VoltsStart_sel_bl  = []
            st.session_state.ChargeNode_sel_bl  = []
            st.session_state.SOCEnd_sel_bl  = []
            st.session_state.DropsCompleted_sel_bl = []
            st.session_state.TimeStamp_sel_bl  = []
            st.session_state.AGV_ID_sel_bl  = []
            st.session_state.SOCStart_sel_bl  = []
            st.session_state.ChargeTime_sel_bl  = []
            st.session_state.TopicName_sel_bl  = []
            st.session_state.VoltsEnd_sel_bl  = []

            st.session_state.Time_cat  = []
            st.session_state.TimeSinceEQ_cat  = []
            st.session_state.RecordID_cat  = []
            st.session_state.DischargeTime_cat  = []
            st.session_state.VoltsStart_cat  = []
            st.session_state.ChargeNode_cat  = []
            st.session_state.SOCEnd_cat  = []
            st.session_state.DropsCompleted_cat = []
            st.session_state.TimeStamp_cat  = []
            st.session_state.AGV_ID_cat  = []
            st.session_state.SOCStart_cat  = []
            st.session_state.ChargeTime_cat  = []
            st.session_state.TopicName_cat  = []
            st.session_state.VoltsEnd_cat  = []

            st.session_state.Time_cat_bl  = []
            st.session_state.TimeSinceEQ_cat_bl  = []
            st.session_state.RecordID_cat_bl  = []
            st.session_state.DischargeTime_cat_bl  = []
            st.session_state.VoltsStart_cat_bl  = []
            st.session_state.ChargeNode_cat_bl  = []
            st.session_state.SOCEnd_cat_bl  = []
            st.session_state.DropsCompleted_cat_bl = []
            st.session_state.TimeStamp_cat_bl  = []
            st.session_state.AGV_ID_cat_bl  = []
            st.session_state.SOCStart_cat_bl  = []
            st.session_state.ChargeTime_cat_bl  = []
            st.session_state.TopicName_cat_bl  = []
            st.session_state.VoltsEnd_cat_bl  = []

            #st.session_state.start_date = st.session_state.date_list[0]
            #st.session_state.end_date = st.session_state.date_list[0]

            st.session_state.uniques = {}
            st.session_state.usecols = []

            #Plots
            st.session_state.plot_bar_0_0 = px.bar([[0],[0]])
            st.session_state.plot_bar_table_0_0 = pd.DataFrame()
            st.session_state.plot_bar_0_1 = px.bar([[0],[0]])
            st.session_state.plot_bar_table_0_1 = pd.DataFrame()

             #anomoly
            st.session_state.data_anomoly = pd.DataFrame()

     except Exception as e:
         exception_viewer(e, 1022)

def do_alarm():
     try:
        # Check if Logs directory exists and has files
        if not os.path.exists(st.session_state.path['Logs']):
            st.warning("No log files found. Please upload files first.")
            return
            
        log_files = os.listdir(st.session_state.path['Logs'])
        if not log_files:
            st.warning("No log files found. Please upload files first.")
            return
            
        _ = pd.Series(log_files)
        st.session_state.log_list = _[ _.str.contains('ALARM') ].values.tolist()[::-1]

        if not st.session_state.log_list:
            st.warning("No ALARM log files found.")
            return

        st.session_state.preset_list = os.listdir('presets') if os.path.exists('presets') else []
        st.session_state.categories_list = os.listdir('categories') if os.path.exists('categories') else []
        st.session_state.replacer_list = os.listdir('replacers') if os.path.exists('replacers') else []

        #get categories
        _ = []
        if st.session_state.categories_list:
            for file in st.session_state.categories_list:
                _.append(pd.read_csv(f'categories\\{file}'))

        #this is a full list of every defined category
        st.session_state.categories = pd.concat(_, ignore_index = True,).reset_index(drop = True).drop_duplicates() if _ else pd.DataFrame()

        #generate date ranges from log_list and initialize date_list start and end indexes to 0
        st.session_state.date_list = []
        for _ in range(len(st.session_state.log_list)):
            _ = st.session_state.log_list[_]        
            st.session_state.date_list.append(date(int(_[6:10]),int(_[11:13]),int(_[14:16])))

        #make blank frames, lists, and dictionaries for scaling later
        st.session_state.data_master = pd.DataFrame()
        st.session_state.data_filtered = pd.DataFrame()

        #This part ONLY runs when the app is first started
        if 'do_alarm' not in st.session_state: 
            st.session_state.do_alarm = True

            #This section is necessary to be able to dynamically access session data since the exec function isn't accessible in streamlit
            st.session_state.Time_sel = []
            st.session_state.Time_sel_bl = []
            st.session_state.Time_cat = []
            st.session_state.Time_cat_bl = []
            st.session_state.TimeStamp_sel = []
            st.session_state.TimeStamp_sel_bl = []
            st.session_state.TimeStamp_cat = []
            st.session_state.TimeStamp_cat_bl = []
            st.session_state.Alarms_sel = []
            st.session_state.Alarms_sel_bl = []
            st.session_state.Alarms_cat = []
            st.session_state.Alarms_cat_bl = []
            st.session_state.TopicName_sel = []
            st.session_state.TopicName_sel_bl = []
            st.session_state.TopicName_cat = []
            st.session_state.TopicName_cat_bl = []

            #st.session_state.start_date = st.session_state.date_list[0]
            #st.session_state.end_date = st.session_state.date_list[0]

            st.session_state.uniques = {}
            st.session_state.usecols = {}

            #plots
            st.session_state.plot_bar_0_0 = px.bar([[0],[0]])
            st.session_state.plot_bar_table_0_0 = pd.DataFrame()
            st.session_state.plot_bar_0_1 = px.bar([[0],[0]])
            st.session_state.plot_bar_table_0_1 = pd.DataFrame()

            #anomoly
            st.session_state.data_anomoly = pd.DataFrame()
            
     except Exception as e:
         exception_viewer(e, 1023)

def do_lwt():
     try:
        # Check if Logs directory exists and has files
        if not os.path.exists(st.session_state.path['Logs']):
            st.warning("No log files found. Please upload files first.")
            return
            
        log_files = os.listdir(st.session_state.path['Logs'])
        if not log_files:
            st.warning("No log files found. Please upload files first.")
            return
            
        _ = pd.Series(log_files)
        st.session_state.log_list = _[ _.str.contains('WILLTOPIC') ].values.tolist()[::-1]

        if not st.session_state.log_list:
            st.warning("No WILLTOPIC log files found.")
            return

        st.session_state.preset_list = os.listdir('presets') if os.path.exists('presets') else []
        st.session_state.categories_list = os.listdir('categories') if os.path.exists('categories') else []
        st.session_state.replacer_list = os.listdir('replacers') if os.path.exists('replacers') else []

        #get categories
        _ = []
        if st.session_state.categories_list:
            for file in st.session_state.categories_list:
                _.append(pd.read_csv(f'categories\\{file}'))

        #this is a full list of every defined category
        st.session_state.categories = pd.concat(_, ignore_index = True,).reset_index(drop = True).drop_duplicates() if _ else pd.DataFrame()

        #generate date ranges from log_list and initialize date_list start and end indexes to 0
        st.session_state.date_list = []
        for _ in range(len(st.session_state.log_list)):
            _ = st.session_state.log_list[_]        
            st.session_state.date_list.append(date(int(_[10:14]),int(_[15:17]),int(_[18:20])))

        #make blank frames, lists, and dictionaries for scaling later
        st.session_state.data_master = pd.DataFrame()
        st.session_state.data_filtered = pd.DataFrame()

        #This part ONLY runs when the app is first started
        if 'do_lwt' not in st.session_state:
            st.session_state.do_lwt = True

            #This section is necessary to be able to dynamically access session data since the exec function isn't accessible in streamlit
            st.session_state.Time_sel = []
            st.session_state.Time_sel_bl = []
            st.session_state.Time_cat = []
            st.session_state.Time_cat_bl = []

            #st.session_state.start_date = st.session_state.date_list[0]
            #st.session_state.end_date = st.session_state.date_list[0]

            st.session_state.uniques = {}
            st.session_state.usecols = {}

            #plots
            st.session_state.plot_bar_0_0 = px.bar([[0],[0]])
            st.session_state.plot_bar_table_0_0 = pd.DataFrame()
            st.session_state.plot_bar_0_1 = px.bar([[0],[0]])
            st.session_state.plot_bar_table_0_1 = pd.DataFrame()

            #anomoly
            st.session_state.data_anomoly = pd.DataFrame()

     except Exception as e:
         exception_viewer(e, 1024)

def do_motion():
     try:
        # Check if Logs directory exists and has files
        if not os.path.exists(st.session_state.path['Logs']):
            st.warning("No log files found. Please upload files first.")
            return
            
        log_files = os.listdir(st.session_state.path['Logs'])
        if not log_files:
            st.warning("No log files found. Please upload files first.")
            return
            
        _ = pd.Series(log_files)
        st.session_state.log_list = _[ _.str.contains('ALARM') ].values.tolist()[::-1]

        if not st.session_state.log_list:
            st.warning("No MOTION log files found.")
            return

        st.session_state.preset_list = os.listdir('presets') if os.path.exists('presets') else []
        st.session_state.categories_list = os.listdir('categories') if os.path.exists('categories') else []
        st.session_state.replacer_list = os.listdir('replacers') if os.path.exists('replacers') else []

        #get categories
        _ = []
        if st.session_state.categories_list:
            for file in st.session_state.categories_list:
                _.append(pd.read_csv(f'categories\\{file}'))

        #this is a full list of every defined category
        st.session_state.categories = pd.concat(_, ignore_index = True,).reset_index(drop = True).drop_duplicates() if _ else pd.DataFrame()

        #generate date ranges from log_list and initialize date_list start and end indexes to 0
        st.session_state.date_list = []
        for _ in range(len(st.session_state.log_list)):
            _ = st.session_state.log_list[_]        
            st.session_state.date_list.append(date(int(_[6:10]),int(_[11:13]),int(_[14:16])))

        #make blank frames, lists, and dictionaries for scaling later
        st.session_state.data_master = pd.DataFrame()
        st.session_state.data_filtered = pd.DataFrame()

        #This part ONLY runs when the app is first started
        if 'do_motion' not in st.session_state: 
            st.session_state.do_motion = True

            #This section is necessary to be able to dynamically access session data since the exec function isn't accessible in streamlit
            st.session_state.Time_sel = []
            st.session_state.Time_sel_bl = []
            st.session_state.Time_cat = []
            st.session_state.Time_cat_bl = []
            st.session_state.TimeStamp_sel = []
            st.session_state.TimeStamp_sel_bl = []
            st.session_state.TimeStamp_cat = []
            st.session_state.TimeStamp_cat_bl = []
            st.session_state.Alarms_sel = []
            st.session_state.Alarms_sel_bl = []
            st.session_state.Alarms_cat = []
            st.session_state.Alarms_cat_bl = []
            st.session_state.TopicName_sel = []
            st.session_state.TopicName_sel_bl = []
            st.session_state.TopicName_cat = []
            st.session_state.TopicName_cat_bl = []

            #st.session_state.start_date = st.session_state.date_list[0]
            #st.session_state.end_date = st.session_state.date_list[0]

            st.session_state.uniques = {}
            st.session_state.usecols = {}

            #plots
            st.session_state.plot_bar_0_0 = px.bar([[0],[0]])
            st.session_state.plot_bar_table_0_0 = pd.DataFrame()
            st.session_state.plot_bar_0_1 = px.bar([[0],[0]])
            st.session_state.plot_bar_table_0_1 = pd.DataFrame()

            #anomoly
            st.session_state.data_anomoly = pd.DataFrame()

     except Exception as e:
         exception_viewer(e, 1025)

######### INIT #########
def switch_init():

    report_type = st.session_state.repot_type

    upload_logs_folder()

    try:
        if report_type == "VMS":
            do_vms()
        elif report_type == "ORDERS":
            do_orders()
        elif report_type == "TRACKING":
            do_tracking()
        elif report_type == "BATTERY":
            do_battery()
        elif report_type == "ALARM":
            do_alarm()
        elif report_type == "WILLTOPIC":
            do_lwt()
        elif report_type == "MOTION":
            do_motion()

        update_init()

    except Exception as e:
        exception_viewer(e, 1026)

def update_init():
    try:

        update_sel_dict()
        update_sel_bl_dict()
        update_cat_dict()
        update_cat_bl_dict()

        st.session_state.start_index = 0
        st.session_state.end_index = 0

    except Exception as e:
        exception_viewer(e, 1027)

######### UTIL #########
def exception_viewer(e, error_code = 0):
    try:
        # Get current system exception
        ex_type, ex_value, ex_traceback = sys.exc_info()
        # Extract unformatter stack traces as tuples
        trace_back = traceback.extract_tb(ex_traceback)
        # Format stacktrace
        stack_trace = list()
        for trace in trace_back:
            stack_trace.append("File : %s , Line : %d, Func.Name : %s, Message : %s" % (trace[0], trace[1], trace[2], trace[3]))

        print("Exception type : %s " % ex_type.__name__)
        print("Exception message : %s" %ex_value)
        print("Stack trace : %s" %stack_trace)

        if 'show_popup' not in st.session_state:
            st.session_state.show_popup = True

        if st.session_state.show_popup:
            st.error(f"**Exception code : 1000 : {error_code}**")
            st.warning(f"Exception type : {ex_type.__name__}", icon="⚠️")
            st.warning(f"Exception message : {ex_value}")
            st.warning(f"Exception stack trace : {stack_trace}")
            if st.button('Close', key=f'close_error_{error_code}'):
                st.session_state.show_popup = False
                st.rerun()

    except Exception as e:
        st.warning(f'ERROR : 1100 : {e}', icon="⚠️")

def plot_bar_0_no_clear():
    try:
        # Filter out records where Alarms column starts with 'clear' (case-insensitive)
        data_to_plot = st.session_state.data_filtered.copy()
        
        # Check if 'Alarms' column exists (for ALARM report type)
        if 'Alarms' in data_to_plot.columns:
            data_to_plot = data_to_plot[~data_to_plot['Alarms'].astype(str).str.lower().str.startswith('clear')]
        
        x_per_y = xpery(data_to_plot[[st.session_state.bar_sel_y_0, st.session_state.bar_sel_x_0]])
        x = st.session_state.bar_sel_x_0
        y = st.session_state.bar_sel_y_0
        
        st.session_state.plot_bar_table_0_0 = x_per_y
        plot0 = px.bar(x_per_y.drop('Total',axis=1), title = f'{y} Per {x} (Clear Hidden)')
        plot0.update_yaxes(range = [0,x_per_y['Total'].max()*1.05])
        plot0.update_layout(xaxis_title = x, yaxis_title = 'Occurances', legend_title = y)
        st.session_state.plot_bar_0_0 = plot0

        x_per_y = xpery(data_to_plot[[st.session_state.bar_sel_x_0, st.session_state.bar_sel_y_0]])
        x = st.session_state.bar_sel_x_0
        y = st.session_state.bar_sel_y_0
        
        st.session_state.plot_bar_table_0_1 = x_per_y
        plot1 = px.bar(x_per_y.drop('Total',axis=1), title = f'{x} Per {y} (Clear Hidden)')
        plot1.update_yaxes(range = [0,x_per_y['Total'].max()*1.05])
        plot1.update_layout(xaxis_title = y, yaxis_title = 'Occurances', legend_title = x)
        st.session_state.plot_bar_0_1 = plot1

        del data_to_plot
        del x_per_y
        del x
        del y
        del plot0
        del plot1
        gc.collect()

    except Exception as e:
        exception_viewer(e, 1028)

main()
