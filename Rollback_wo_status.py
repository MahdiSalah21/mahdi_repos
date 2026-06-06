from psdi.mbo import MboConstants
from java.util import Date

STATUT_ANNULE    = "DI_ANNULEE"
STATUTS_CLOSED   = ["DI_ANNULEE", "DI_REALISEE", "DI_REFUSEE"]
STATUTS_NOACTION = ["DI_ACCEPTEE", "DI_CREEE", "FILATT"]

ORDRE_STATUTS = [
    "DI_ANNULEE",
    "DI_REALISEE",
    "DI_REFUSEE",
    "RESOLU",
    "DI_ATTENTE",
    "DI_ACCEPTEE",
    "ENCRS",
    "FILATT",
    "DI_CREEE",
]

ticketid = mbo.getString("TICKETID")
classe   = mbo.getString("CLASS")

service.log("===== ROLLBACK DI : " + ticketid + " =====")

tkSet = None

try:
    if mbo.getString("STATUS") != STATUT_ANNULE:
        service.log(ticketid + " : pas en DI_ANNULEE - skip")
        raise SystemExit()

    tkSet = mbo.getMboSet("TKSTATUS")
    tkSet.setOrderBy("CHANGEDATE DESC, TKSTATUSID DESC")
    tkSet.reset()

    prev_status  = None
    can_row      = None
    found_annule = False

    tk = tkSet.moveFirst()
    while tk is not None:
        status_row = tk.getString("STATUS")
        if not found_annule:
            if status_row == STATUT_ANNULE:
                found_annule = True
                can_row = tk
        else:
            prev_status = status_row
            prev_date = tk.getDate("CHANGEDATE")
            break
        tk = tkSet.moveNext()

    if not found_annule or prev_status is None:
        service.log_warn(ticketid + " : historique introuvable - skip")
        raise SystemExit()

    if prev_status in STATUTS_CLOSED:
        service.log_warn(ticketid + " : statut precedent [" + prev_status + "] est CLOSED - skip")
        raise SystemExit()

    service.log(ticketid + " : rollback vers [" + prev_status + "]")

    try:
        can_row.delete(MboConstants.NOACCESSCHECK)
        service.log(ticketid + " : ligne TKSTATUS [DI_ANNULEE] supprimee")
    except Exception as del_err:
        service.log_warn(ticketid + " : suppression TKSTATUS : " + str(del_err))

  
    mbo.setValue("HISTORYFLAG", 0, MboConstants.NOACCESSCHECK)
    service.log(ticketid + " : HISTORYFLAG remis a 0")

    try:
        mbo.setValue("TRI_SENDNOTIF",  0, MboConstants.NOACCESSCHECK)
        mbo.setValue("SA_DIANOTIFIER", 0, MboConstants.NOACCESSCHECK)
    except Exception as flag_err:
        service.log_warn(ticketid + " : flags notif : " + str(flag_err))

   
    flags = MboConstants.NOACCESSCHECK | MboConstants.NOVALIDATION_AND_NOACTION
    
    mbo.setFieldFlag("STATUS", MboConstants.READONLY, False)
    mbo.getMboValue("STATUS").setValue(prev_status, flags)
    
    if prev_date is not None:
        mbo.setFieldFlag("STATUSDATE", MboConstants.READONLY, False)
        mbo.getMboValue("STATUSDATE").setValue(prev_date, flags)
        
    service.log(ticketid + " : forcage du STATUS a [" + prev_status + "] OK")

    service.log("===== ROLLBACK REUSSI : " + ticketid + " -> " + prev_status + " =====")

except SystemExit:
    pass
except Exception as e:
    service.log_error("===== ERREUR " + ticketid + " : " + str(e) + " =====")