msfs_mode = 1

# -----
# User configuration section
# -----

# If you encounter issues, set this to True. The line should look like: "verboseLog = True". This enables very detailed logging in couatl.log. False by default.
verboseLog = False

# Show the data source (VATSIM or Simbrief) on the VDGS display. True by default. WARNING: If you disable this, you won't know if the data is from VATSIM or Simbrief, resulting in possible confusion. Only change if you really are certain you don't want this
showDataSource = True

# -----
# End of user configuration. Do not modify anything below this line unless you know what you are doing.
# -----

# This is the prefix for all log messages in couatl.log. These are off by default to prevent flooding the log file
handlerID = "<Yourname> <Airport ICAO> Handler log: "

# -----
# CDM API to GSX VDGS handler
# -----

# Array with all the VDGS types the handler supports
vdgsTypes = ['SafeDockTS24']

handlerCycleRunning = False

def cleanVDGS():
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

def vdgsTypeCheck():
    global vdgsTypes
    vtcResult = False
    for i in vdgsTypes:
        if i in getGate().parkingSystem:
            vtcResult = True
    return vtcResult

def getCID():
    gC_globalVarReturn = getGlobalPersistentVariable('vatsim_cid')
    gC_CID = 0
    gC_CIDSet = False

    # Ensures that by the time this function returns something, it'll either be a valid CID or 0
    while not gC_CIDSet:
        # First pass to check if the variable doesn't exist or isn't a valid number
        if gC_globalVarReturn == None or gC_globalVarReturn.isdigit() == False:
            gC_userMenuInput = inputBox('Enter your VATSIM CID or set to 0 if you don\'t use VATSIM:', 'CDM to VDGS Handler', '0')
            # Second pass to check user input validity
            if gC_userMenuInput == None or gC_userMenuInput.isdigit() == False:
                showMessage('Invalid input. Please make sure you type just numbers without spaces. If you do not use VATSIM, type just 0 or leave the field empty.', timeout=10)
                truewait(1000)
            else:
                setGlobalPersistentVariable('vatsim_cid', gC_userMenuInput)
                gC_CID = gC_userMenuInput
                gC_CIDSet = True
        else:
            gC_CID = gC_globalVarReturn
            gC_CIDSet = True
    
    if verboseLog:
        print(f'{handlerID}VATSIM CID function data:\nGlobal persistent variable return initial: {gC_globalVarReturn}\nCurrent global persistent variable: {getGlobalPersistentVariable("vatsim_cid")}\nCurrent CID to return: {gC_CID}')
    return gC_CID

# Input is a string of 4 numbers in HHMM or 6 numbers in HHMMSS, output is a time object that takes real time and adds the hhmmss time to it
def hhmmssToObj(hhmmss):
    irlTimeInt = time.time()
    irlTimeObj = time.gmtime(irlTimeInt)
    irlIntBase = irlTimeInt - irlTimeObj[3] * 3600 - irlTimeObj[4] * 60 - irlTimeObj[5]
    hh = int(hhmmss[0:2])
    mm = int(hhmmss[2:4])
    ss = hhmmss[4:6]

    # ss can be omitted, this is the fallback to ensure that if it is not present, nothing breaks
    if ss == '':
        ss = 0
    else:
        ss = int(ss)

    tgtInt = irlIntBase + hh * 3600 + mm * 60 + ss

    # If it detects that target time is more than 12 hours before current time, it adds 24 hours to the integer to have it cross over into the next day. This is a fallback to ensure that people who load in at 2355Z with a TOBT of 0015Z, for instance, don't have "+23 hours" as their TTD but rather have the correct "-20 minutes"
    if (irlTimeInt - tgtInt) > 43200:
        if verboseLog:
            print(f'{handlerID}Adding 24 hours to time to account for day rollover.')
        tgtInt = tgtInt + (24 * 3600)

    if verboseLog:
        print(f'{handlerID}hhmmssToObj function variables:\nInput Time String: {hhmmss}\nCurrent IRL Time (int): {irlTimeInt}\nCurrent IRL Time (obj): {irlTimeObj}\nIRL Time Base (int): {irlIntBase}\nTarget Time (int): {tgtInt}\nTarget Time (obj): {time.gmtime(tgtInt)}')

    return time.gmtime(tgtInt)

def formatTime(hhmmss):
    return f'{hhmmss[0:2]}:{hhmmss[2:4]}'

def splitSBTime(timeObj):
    return f'{timeObj[3]:02d}:{timeObj[4]:02d}'

def compareTime(ttc, isGameTime):
    # ttc - Time to compare
    timeRef = time.time()

    if isGameTime:
        timeRef = executeCalculatorCode('(E:ABSOLUTE TIME, seconds)') - 62135596800

    timeCompared = calendar.timegm(ttc) - timeRef

    # Converts seconds to HHMM. :02d formats it such that there is a leading zero if needed
    if timeCompared > 0:
        timeRemainingH = int(timeCompared // 3600)
        timeRemainingM = int((timeCompared % 3600) // 60)

        if timeRemainingH > 0:
            ttcReturn = f'-{timeRemainingH}:{timeRemainingM:02d}' 
        else:
            ttcReturn = f'-{timeRemainingM:02d}'

    if timeCompared < 0:
        timeRemainingH = int(-timeCompared // 3600)
        timeRemainingM = int((-timeCompared % 3600) // 60)

        if timeRemainingH > 0:
            ttcReturn = f'{timeRemainingH}:{timeRemainingM:02d}'
        else:
            ttcReturn = f'{timeRemainingM:02d}'

    if timeCompared == 0:
        ttcReturn = '0'

    if verboseLog:
        print(f'{handlerID}Time comparison function variables:\nTime to Compare: {ttc}\nIs Game Time: {isGameTime}\nReference Time: {timeRef}\nCompared Time (seconds): {timeCompared}\nTime Remaining (H): {timeRemainingH}\nTime Remaining (M): {timeRemainingM}\nReturned TTD: {ttcReturn}')

    return ttcReturn

def getSimbriefData():
    sbDataPresent = False
    sbTOBT = ''
    sbETD = [0,0,0,0,0]
    sbTimeToETD = ''
    sbRWY = ''
    sbSID = ''

    sb = getSimbrief()

    if sb:
        if sb.last_error:
            print(f'{handlerID}Simbrief Error: {sb.last_error}')
        else:
            sbTOBT = splitSBTime(sb.sched_out)
            sbETD = splitSBTime(sb.sched_off)
            sbTimeToETD = compareTime(sb.sched_off, True)
            sbRWY = sb.plan_rwy
            sbSID = sb.sid_ident

            sbDataPresent = True

    if verboseLog:
        print(f'{handlerID}Simbrief function variable log:\nSimbrief Data Present: {sbDataPresent}\nTOBT: {sbTOBT}\nETD: {sbETD}\nTime to ETD: {sbTimeToETD}\nRunway: {sbRWY}\nSID: {sbSID}')

    return sbDataPresent, sbTOBT, sbETD, sbTimeToETD, sbRWY, sbSID

def testVATSIM(cid):
    vtDataPresent = False
    vtCallsign = ''

    VATSIMApiReturn = fetchJson('https://data.vatsim.net/v3/vatsim-data.json', 10, True)

    # In case the VATSIM Datafile goes down, prevent data returns
    if VATSIMApiReturn == None:
        print(f'{handlerID}VATSIM datafile returned no data.')

    else:
        for pilot in VATSIMApiReturn['pilots']:
            if pilot['cid'] == int(cid):
                vtCallsign = pilot['callsign']
                vtDataPresent = True

    if verboseLog:
        print(f'{handlerID}VATSIM function variable log:\nVATSIM API Data Present: {vtDataPresent}\nCallsign: {vtCallsign}')

    return vtDataPresent, vtCallsign

def getCDM(callsign):
    vCDMAPIOffline = False
    vCDMTOBT = ''
    vCDMTSAT = ''
    vCDMCTOT = ''
    vCDMTimeToCTOT = ''
    vCDMDepInfo = ''
    vCDMRWY = ''
    vCDMSID = ''
    vFLSType = ''

    CDMAPIReturn = fetchJson(f'https://api.viffsys.com/ifps/callsign?callsign={callsign}', timeout=10, etag=True)

    # CDM API can, on rare occasions, be down, this is a fallback for that
    if CDMAPIReturn == None:
        print(f'{handlerID}CDM API returned no data.')
        CDMAPIOffline = True
    else:
        if CDMAPIReturn['isCdm']:
            vCDMTOBT = CDMAPIReturn['cdmData']['tobt']
            vCDMTSAT = CDMAPIReturn['cdmData']['tsat']
            vCDMCTOT = CDMAPIReturn['cdmData']['ctot']
            vCDMTimeToCTOT = compareTime(hhmmssToObj(vCDMCTOT), False)
            
            CDMDepInfo = ((CDMAPIReturn['cdmData'])['depInfo']).split('/')
            vCDMRWY = CDMDepInfo[0]
            if len(CDMDepInfo[1]) > 6:
                vCDMSID = f'{CDMDepInfo[1][0:4]}{CDMDepInfo[1][-2:]}'
            else:
                vCDMSID = CDMDepInfo[1]
        else:
            vCDMTOBT = CDMAPIReturn['tobt']
            vCDMTSAT = ''
            vCDMCTOT = CDMAPIReturn['ctot']
            if vCDMCTOT != '':
                vCDMTimeToCTOT = compareTime(hhmmssToObj(vCDMCTOT), False)

        vFLSType = CDMAPIReturn['atfcmStatus']

    if verboseLog:
        print(f'{handlerID}CDM function variable log:\nCDM API Offline: {vCDMAPIOffline}\nTOBT: {vCDMTOBT}\nTSAT: {vCDMTSAT}\nCTOT: {vCDMCTOT}\nTime to CTOT: {vCDMTimeToCTOT}\nRunway: {vCDMRWY}\nSID: {vCDMSID}\nFLS Type: {vFLSType}')

    return vCDMAPIOffline, vCDMTOBT, vCDMTSAT, vCDMCTOT, vCDMTimeToCTOT, vCDMRWY, vCDMSID, vFLSType

def CDMHandlerHub():
    sbPass = False
    varVATSIMCID = 0

    varVATSIMCID = getCID()

    # Only run the script if the VDGS system is valid
    if not vdgsTypeCheck():
        print(f'{handlerID}VDGS System is not supported.')
    else:
        # Delay to give GSX time to initialize
        truewait(5000)
        cleanVDGS()

        while True:
            # Checks to make sure Simbrief data is valid
            if not sbPass:
                sbData = getSimbrief()
                if sbData:
                    if sbData.last_error:
                        truewait(10000)
                        pass
                    else:
                      sbPass = True
                else:
                    truewait(10000)
                    pass

            else:
                if verboseLog:
                    print(f'{handlerID}Starting handler cycle')

                vTestVATSIM = testVATSIM(varVATSIMCID)
                vGetSB = getSimbriefData()

                if verboseLog:
                    print(f'{handlerID}VATSIM Data Present: {vTestVATSIM[0]}, Simbrief Data Present: {vGetSB[0]}')

                if vTestVATSIM[0] == True:
                    vGetCDM = getCDM(vTestVATSIM[1])
                    if vGetCDM[0] == True:
                        if verboseLog:
                            print(f'{handlerID}CDM API is offline, using Simbrief data as fallback.')
                        setVDGS(vGetSB[1], vGetSB[1], vGetSB[2], vGetSB[3], vGetSB[4], vGetSB[5], '', 'SIMBRF')
                    else:
                        setVDGS(vGetCDM[1], vGetCDM[2], vGetCDM[3], vGetCDM[4], vGetCDM[5], vGetCDM[6], vGetCDM[7], 'VATSIM')

                else:
                    if vGetSB[0] == True:
                        setVDGS(vGetSB[1], vGetSB[1], vGetSB[2], vGetSB[3], vGetSB[4], vGetSB[5], '', 'SIMBRF')

                truewait(30000)
                
def setVDGS(vTOBT, vTSAT, vCTOT, vTTC, vSID, vRWY, FLSType, dataType):
    isFLS = False
    if not showDataSource:
        dataType = ''
         
    if vTOBT == '':
        dTOBT = '----'
    else:
        dTOBT = vTOBT

    if vTSAT == '':
        dTSAT = '----'
    else:
        dTSAT = vTSAT

    if vCTOT == '':
        dCTOT = '----'
    else:
        dCTOT = vCTOT

    if vTTC == '':
        dTTC = ''
    else:
        dTTC = vTTC

    if vSID == '':
        dSID = '----'
    else:
        dSID = vSID

    if vRWY == '':
        dRWY = '----'
    else:
        dRWY = vRWY

    if FLSType == 'FLS-NRA' or FLSType == 'FLS-CDM':
        actionLine1 = 'UPDATE'
        actionLine2 = 'TOBT'
    elif FLSType == 'FLS-MR' or FLSType == 'FLS-GS' or FLSType == 'FLS-P':
        actionLine1 = 'INFORM'
        actionLine2 = 'ATC'

    if FLSType != '':
        isFLS = True

    if verboseLog:
        print(f'{handlerID}VDGS display function variables:\nTOBT: {dTOBT}\nTSAT: {dTSAT}\nCTOT: {dCTOT}\nTime to CTOT: {dTTC}\nRunway: {dRWY}\nSID: {dSID}\nFLS Type: {FLSType}\nData Source: {dataType}')

    if isFLS:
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
                            {"red": actionLine1},
                            {"red": actionLine2},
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
                        dTOBT,
                        "TSAT",
                        dTSAT,
                        "",
                        dataType
                    ], "duration": 10000},
                    {"lines": [
                        "",
                        "CTOT",
                        dCTOT,
                        dTTC,
                        "",
                        dataType
                    ], "duration": 10000},
                    {"lines": [
                        "RWY",
                        dRWY,
                        "SID",
                        dSID,
                        "",
                        dataType
                    ], "duration": 10000}
                ]
            }
            }
        })

# Locks the handler cycle to prevent multiple instances of the cycle running at the same time
def CDMHandlerCycleLock():
    global handlerCycleRunning
    if verboseLog:
        print(f'{handlerID}Handler cycle running: {handlerCycleRunning}')
    if not handlerCycleRunning:
        handlerCycleRunning = True
        CDMHandlerHub()

# -----
# Handler initiation calls
# -----

def onAircraftEngaged(self):
    runAsync(CDMHandlerCycleLock)

def onBoardingRequested(self):
    runAsync(CDMHandlerCycleLock)

def onRefuelingRequested(self):
    runAsync(CDMHandlerCycleLock)

# Handler script created by Linas / Likeusb. Contacts: @likeusb on Discord. v2.0.0