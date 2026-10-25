msfs_mode = 1

# -----
# User configuration section
# -----

# If you encounter issues, set this to True. The line should look like: "verbose_log = True". This enables very detailed logging in couatl.log. False by default.
verbose_log = False

# Show the data source (VATSIM or Simbrief) on the VDGS display. True by default. WARNING: If you disable this, you won't know if the data is from VATSIM or Simbrief, resulting in possible confusion. Only change if you really are certain you don't want this
show_data_source = True

# -----
# End of user configuration. Do not modify anything below this line unless you know what you are doing.
# -----

# This is the prefix for all log messages in couatl.log. These are off by default to prevent flooding the log file
handler_id = "Yourname ICAO Handler log: "

# -----
# CDM API to GSX VDGS handler
# -----

# Array with all the VDGS types the handler supports
vdgs_types = ['SafeDockTS24']

handler_cycle_running = False

def clean_vdgs():
    addVdgsMessage({
        "id": "passenger_cargo_info",
        "display": {
            "narrow": {
                "pages": [
                    {"lines": [
                        ''
                    ], "duration": 0}
                ]
            }
        }
    })
    addVdgsMessage({
        "id": "chock_and_gate_display",
        "display": {
            "narrow": {
                "pages": [
                    {"lines": [
                        ''
                    ], "duration": 0}
                ]
            }
        }
    })
    addVdgsMessage({
        "id": "flight_information",
        "display": {
            "narrow": {
                "pages": [
                    {"lines": [
                        ''
                    ], "duration": 0}
                ]
            }
        }
    })
    addVdgsMessage({
        "id": "connections_display",
        "display": {
            "narrow": {
                "pages": [
                    {"lines": [
                        ''
                    ], "duration": 0}
                ]
            }
        }
    })

def vdgs_type_check():
    global vdgs_types
    vtc_result = False
    for i in vdgs_types:
        if i in getGate().parkingSystem:
            vtc_result = True
    return vtc_result

def get_cid():
    g_c_global_var_return = getGlobalPersistentVariable('vatsim_cid')
    g_c_cid = 0
    g_c_cid_set = False

    # Ensures that by the time this function returns something, it'll either be a valid CID or 0
    while not g_c_cid_set:
        # First pass to check if the variable doesn't exist or isn't a valid number
        if g_c_global_var_return == None or g_c_global_var_return.isdigit() == False:
            g_c_user_menu_input = inputBox('Enter your VATSIM CID or set to 0 if you don\'t use VATSIM:', 'CDM to VDGS Handler', '0')
            # Second pass to check user input validity
            if g_c_user_menu_input == None or g_c_user_menu_input.isdigit() == False:
                showMessage('Invalid input. Please make sure you type just numbers without spaces. If you do not use VATSIM, type just 0 or leave the field empty.', timeout=10)
                truewait(1000)
            else:
                setGlobalPersistentVariable('vatsim_cid', g_c_user_menu_input)
                g_c_cid = g_c_user_menu_input
                g_c_cid_set = True
        else:
            g_c_cid = g_c_global_var_return
            g_c_cid_set = True
    
    if verbose_log:
        print(f'{handler_id}VATSIM CID function data:\nGlobal persistent variable return initial: {g_c_global_var_return}\nCurrent global persistent variable: {getGlobalPersistentVariable("vatsim_cid")}\nCurrent CID to return: {g_c_cid}')
    return g_c_cid

# Input is a string of 4 numbers in HHMM or 6 numbers in HHMMSS, output is a time object that takes real time and adds the hhmmss time to it
def hhmmss_to_obj(hhmmss):
    irl_time_int = time.time()
    irl_time_obj = time.gmtime(irl_time_int)
    irl_int_base = irl_time_int - irl_time_obj[3] * 3600 - irl_time_obj[4] * 60 - irl_time_obj[5]
    hh = int(hhmmss[0:2])
    mm = int(hhmmss[2:4])
    ss = hhmmss[4:6]

    # ss can be omitted, this is the fallback to ensure that if it is not present, nothing breaks
    if ss == '':
        ss = 0
    else:
        ss = int(ss)

    tgt_int = irl_int_base + hh * 3600 + mm * 60 + ss

    # If it detects that target time is more than 12 hours before current time, it adds 24 hours to the integer to have it cross over into the next day. This is a fallback to ensure that people who load in at 2355Z with a TOBT of 0015Z, for instance, don't have "+23 hours" as their TTD but rather have the correct "-20 minutes"
    if (irl_time_int - tgt_int) > 43200:
        if verbose_log:
            print(f'{handler_id}Adding 24 hours to time to account for day rollover.')
        tgt_int = tgt_int + (24 * 3600)

    if verbose_log:
        print(f'{handler_id}hhmmss_to_obj function variables:\nInput Time String: {hhmmss}\nCurrent IRL Time (int): {irl_time_int}\nCurrent IRL Time (obj): {irl_time_obj}\nIRL Time Base (int): {irl_int_base}\nTarget Time (int): {tgt_int}\nTarget Time (obj): {time.gmtime(tgt_int)}')

    return time.gmtime(tgt_int)

def format_time(hhmmss):
    if hhmmss == '':
        return ''
    else:
        return f'{hhmmss[0:2]}:{hhmmss[2:4]}'

def split_sb_time(time_obj):
    return f'{time_obj[3]:02d}:{time_obj[4]:02d}'

def compare_time(ttc, is_game_time):
    # ttc - Time to compare
    time_ref = time.time()

    if is_game_time:
        time_ref = executeCalculatorCode('(E:ABSOLUTE TIME, seconds)') - 62135596800

    time_compared = calendar.timegm(ttc) - time_ref

    # Converts seconds to HHMM. :02d formats it such that there is a leading zero if needed
    if time_compared > 0:
        time_remaining_h = int(time_compared // 3600)
        time_remaining_m = int((time_compared % 3600) // 60)

        if time_remaining_h > 0:
            ttc_return = f'-{time_remaining_h}:{time_remaining_m:02d}' 
        else:
            ttc_return = f'-{time_remaining_m:02d}'

    if time_compared < 0:
        time_remaining_h = int(-time_compared // 3600)
        time_remaining_m = int((-time_compared % 3600) // 60)

        if time_remaining_h > 0:
            ttc_return = f'{time_remaining_h}:{time_remaining_m:02d}'
        else:
            ttc_return = f'{time_remaining_m:02d}'

    if time_compared == 0:
        ttc_return = '0'

    if verbose_log:
        print(f'{handler_id}Time comparison function variables:\nTime to Compare: {ttc}\nIs Game Time: {is_game_time}\nReference Time: {time_ref}\nCompared Time (seconds): {time_compared}\nTime Remaining (H): {time_remaining_h}\nTime Remaining (M): {time_remaining_m}\nReturned TTD: {ttc_return}')

    return ttc_return

def get_simbrief_data():
    sb_data_present = False
    sb_tobt = ''
    sb_etd = [0,0,0,0,0]
    sb_time_to_etd = ''
    sb_rwy = ''
    sb_sid = ''

    sb = getSimbrief()

    if sb:
        if sb.last_error:
            print(f'{handler_id}Simbrief Error: {sb.last_error}')
        else:
            sb_tobt = split_sb_time(sb.sched_out)
            sb_etd = split_sb_time(sb.sched_off)
            sb_time_to_etd = compare_time(sb.sched_off, True)
            sb_rwy = sb.plan_rwy
            sb_sid = sb.sid_ident

            sb_data_present = True

    if verbose_log:
        print(f'{handler_id}Simbrief function variable log:\nSimbrief Data Present: {sb_data_present}\nTOBT: {sb_tobt}\nETD: {sb_etd}\nTime to ETD: {sb_time_to_etd}\nRunway: {sb_rwy}\nSID: {sb_sid}')

    return sb_data_present, sb_tobt, sb_etd, sb_time_to_etd, sb_rwy, sb_sid

def test_vatsim(cid):
    vt_data_present = False
    vt_callsign = ''

    vatsim_api_return = fetchJson('https://data.vatsim.net/v3/vatsim-data.json', 10, True)

    # In case the VATSIM Datafile goes down, prevent data returns
    if vatsim_api_return == None:
        print(f'{handler_id}VATSIM datafile returned no data.')

    else:
        for pilot in vatsim_api_return['pilots']:
            if pilot['cid'] == int(cid):
                vt_callsign = pilot['callsign']
                vt_data_present = True

    if verbose_log:
        print(f'{handler_id}VATSIM function variable log:\nVATSIM API Data Present: {vt_data_present}\nCallsign: {vt_callsign}')

    return vt_data_present, vt_callsign

def get_cdm(callsign):
    v_cdm_api_offline = False
    v_cdm_tobt = ''
    v_cdm_tsat = ''
    v_cdm_ctot = ''
    v_cdm_time_to_ctot = ''
    v_cdm_dep_info = ''
    v_cdm_rwy = ''
    v_cdm_sid = ''
    v_fls_type = ''

    cdm_api_return = fetchJson(f'https://api.viffsys.com/ifps/callsign?callsign={callsign}', timeout=10, etag=True)

    # CDM API can, on rare occasions, be down, this is a fallback for that
    if cdm_api_return == None:
        print(f'{handler_id}CDM API returned no data.')
        CDMAPIOffline = True
    else:
        if cdm_api_return['isCdm']:
            v_cdm_tobt = format_time(cdm_api_return['cdmData']['tobt'])
            v_cdm_tsat = format_time(cdm_api_return['cdmData']['tsat'])
            v_cdm_ctot = format_time(cdm_api_return['cdmData']['ctot'])
            if v_cdm_ctot != '':
                v_cdm_time_to_ctot = compare_time(hhmmss_to_obj(v_cdm_ctot), False)
            
            if (cdm_api_return['cdmData'])['depInfo'] != '':
                cdm_dep_info = ((cdm_api_return['cdmData'])['depInfo']).split('/')
                v_cdm_rwy = cdm_dep_info[0]
                if len(cdm_dep_info[1]) > 6:
                    v_cdm_sid = f'{cdm_dep_info[1][0:4]}{cdm_dep_info[1][-2:]}'
                else:
                    v_cdm_sid = cdm_dep_info[1]
        else:
            v_cdm_tobt = format_time(cdm_api_return['tobt'])
            v_cdm_tsat = ''
            v_cdm_ctot = format_time(cdm_api_return['ctot'])
            if v_cdm_ctot != '':
                v_cdm_time_to_ctot = compare_time(hhmmss_to_obj(v_cdm_ctot), False)

        v_fls_type = cdm_api_return['atfcmStatus']

    if verbose_log:
        print(f'{handler_id}CDM function variable log:\nCDM API Offline: {v_cdm_api_offline}\nTOBT: {v_cdm_tobt}\nTSAT: {v_cdm_tsat}\nCTOT: {v_cdm_ctot}\nTime to CTOT: {v_cdm_time_to_ctot}\nRunway: {v_cdm_rwy}\nSID: {v_cdm_sid}\nFLS Type: {v_fls_type}')

    return v_cdm_api_offline, v_cdm_tobt, v_cdm_tsat, v_cdm_ctot, v_cdm_time_to_ctot, v_cdm_rwy, v_cdm_sid, v_fls_type

def cdm_handler_hub():
    sb_pass = False
    var_vatsim_cid = 0

    var_vatsim_cid = get_cid()

    # Only run the script if the VDGS system is valid
    if not vdgs_type_check():
        print(f'{handler_id}VDGS System is not supported.')
    else:
        # Delay to give GSX time to initialize
        truewait(5000)
        clean_vdgs()

        while True:
            # Checks to make sure Simbrief data is valid
            if not sb_pass:
                sb_data = getSimbrief()
                if sb_data:
                    if sb_data.last_error:
                        truewait(10000)
                        pass
                    else:
                      sb_pass = True
                else:
                    truewait(10000)
                    pass

            else:
                if verbose_log:
                    print(f'{handler_id}Starting handler cycle')

                v_test_vatsim = test_vatsim(var_vatsim_cid)
                v_get_sb = get_simbrief_data()

                if verbose_log:
                    print(f'{handler_id}VATSIM Data Present: {v_test_vatsim[0]}, Simbrief Data Present: {v_get_sb[0]}')

                if v_test_vatsim[0] == True:
                    v_get_cdm = get_cdm(v_test_vatsim[1])
                    if v_get_cdm[0] == True:
                        if verbose_log:
                            print(f'{handler_id}CDM API is offline, using Simbrief data as fallback.')
                        set_vdgs(v_get_sb[1], v_get_sb[1], v_get_sb[2], v_get_sb[3], v_get_sb[4], v_get_sb[5], '', 'SIMBRF')
                    else:
                        set_vdgs(v_get_cdm[1], v_get_cdm[2], v_get_cdm[3], v_get_cdm[4], v_get_cdm[5], v_get_cdm[6], v_get_cdm[7], 'VATSIM')

                else:
                    if v_get_sb[0] == True:
                        set_vdgs(v_get_sb[1], v_get_sb[1], v_get_sb[2], v_get_sb[3], v_get_sb[4], v_get_sb[5], '', 'SIMBRF')

                truewait(30000)
                
def set_vdgs(v_tobt, v_tsat, v_ctot, v_ttc, v_sid, v_rwy, fls_type, data_type):
    is_fls = False
    action_line_1 = ''
    action_line_2 = ''
    if not show_data_source:
        data_type = ''
         
    if v_tobt == '':
        d_tobt = '----'
    else:
        d_tobt = v_tobt

    if v_tsat == '':
        d_tsat = '----'
    else:
        d_tsat = v_tsat

    if v_ctot == '':
        d_ctot = '----'
    else:
        d_ctot = v_ctot

    if v_ttc == '':
        d_ttc = ''
    else:
        d_ttc = v_ttc

    if v_sid == '':
        d_sid = '------'
    else:
        d_sid = v_sid

    if v_rwy == '':
        d_rwy = '---'
    else:
        d_rwy = v_rwy

    if fls_type == 'FLS-NRA' or fls_type == 'FLS-CDM':
        action_line_1 = 'UPDATE'
        action_line_2 = 'TOBT'
        is_fls = True
    elif fls_type == 'FLS-MR' or fls_type == 'FLS-GS' or fls_type == 'FLS-P':
        action_line_1 = 'INFORM'
        action_line_2 = 'ATC'
        is_fls = True

    if verbose_log:
        print(f'{handler_id}VDGS display function variables:\nTOBT: {d_tobt}\nTSAT: {d_tsat}\nCTOT: {d_ctot}\nTime to CTOT: {d_ttc}\nRunway: {d_rwy}\nSID: {d_sid}\nFLS Type: {fls_type}\nData Source: {data_type}')

    if is_fls:
        addVdgsMessage({
            "id": "flight_information",
            "display": {
                "narrow": {
                    "pages": [
                        {"lines": [
                            "",
                            {"red": "ATFCM"},
                            {"red": "FLS"},
                            {"red": "FLTPLN"},
                            {"red": "SUSPND"},
                            ""
                        ], "duration": 10000},
                        {"lines": [
                            "",
                            "",
                            {"red": action_line_1},
                            {"red": action_line_2},
                            "",
                            ""
                        ], "duration": 5000}
                    ]
                }
            }
        })
    else:
        addVdgsMessage({
            "id": "flight_information",
            "display": {
            "narrow": {
                "pages": [
                    {"lines": [
                        "TOBT",
                        d_tobt,
                        "TSAT",
                        d_tsat,
                        "",
                        data_type
                    ], "duration": 10000},
                    {"lines": [
                        "",
                        "CTOT",
                        d_ctot,
                        d_ttc,
                        "",
                        data_type
                    ], "duration": 10000},
                    {"lines": [
                        "RWY",
                        d_rwy,
                        "SID",
                        d_sid,
                        "",
                        data_type
                    ], "duration": 10000}
                ]
            }
            }
        })

# Locks the handler cycle to prevent multiple instances of the cycle running at the same time
def cdm_handler_cycle_lock():
    global handler_cycle_running
    if verbose_log:
        print(f'{handler_id}Handler cycle running: {handler_cycle_running}')
    if not handler_cycle_running:
        handler_cycle_running = True
        cdm_handler_hub()

# -----
# Handler initiation calls
# -----

def onAircraftEngaged(self):
    runAsync(cdm_handler_cycle_lock)

def onBoardingRequested(self):
    runAsync(cdm_handler_cycle_lock)

def onRefuelingRequested(self):
    runAsync(cdm_handler_cycle_lock)

# Handler script created by Linas / Likeusb. Contacts: @likeusb on Discord. v2.0.1