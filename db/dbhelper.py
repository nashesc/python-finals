import os
from sqlite3 import connect, Row

database:str = os.environ.get('DEVFEST_DB', 'db/devfest.db')

ROLE_SORT_ORDERS: dict[str, str] = {
    "id_desc": "`id` DESC",
    "role_priority": (
        "CASE `role` "
        "WHEN 'speaker' THEN 1 "
        "WHEN 'volunteer' THEN 2 "
        "WHEN 'participant' THEN 3 "
        "ELSE 4 END ASC, `lastname` ASC, `firstname` ASC"
    ),
    "role_reverse": (
        "CASE `role` "
        "WHEN 'participant' THEN 1 "
        "WHEN 'volunteer' THEN 2 "
        "WHEN 'speaker' THEN 3 "
        "ELSE 4 END ASC, `lastname` ASC, `firstname` ASC"
    ),
    "lastname_asc": "`lastname` ASC, `firstname` ASC",
    "age_asc": "`age` ASC, `lastname` ASC",
    "age_desc": "`age` DESC, `lastname` ASC",
}

def getprocess(sql:str, vals:list)->list:
    conn:any = None
    cursor:any = None
    data:list = []
    try:
        conn = connect(database)
        conn.row_factory = Row
        cursor = conn.cursor()
        cursor.execute(sql, vals)
        data = cursor.fetchall()
    except Exception as e:
        print(f"Error: {e}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    return data

def postprocess(sql:str, vals:list)->bool:
    conn:any = None
    cursor:any = None
    result:bool = False
    try:
        conn = connect(database)
        cursor = conn.cursor()
        cursor.execute(sql, vals)
        conn.commit()
        result = cursor.rowcount > 0
    except Exception as e:
        if conn:
            conn.rollback()
        print(f"Error: {e}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    return result

def getall(table:str)->list:
    sql:str = f"SELECT * FROM `{table}`"
    return getprocess(sql, [])

def getrecord(table:str,**kwargs)->list:
    keys:list = list(kwargs.keys())
    vals:list = list(kwargs.values())
    flds:list = []
    [flds.append("`"+key+"`=?") for key in keys]
    fld:str = " AND ".join(flds)
    sql:str = f"SELECT * FROM `{table}` WHERE {fld}"
    return getprocess(sql, vals)

def deleterecord(table:str,**kwargs)->bool:
    keys:list = list(kwargs.keys())
    vals:list = list(kwargs.values())
    flds:list = []
    [flds.append("`"+key+"`=?") for key in keys]
    fld:str = " AND ".join(flds)
    sql:str = f"DELETE FROM `{table}` WHERE {fld}"
    return postprocess(sql, vals)

def addrecord(table:str,**kwargs)->bool:
    keys:list = list(kwargs.keys())
    vals:list = list(kwargs.values())
    q:list = ['?']*len(keys)
    qmarks:str = ",".join(q)
    flds:str = "`,`".join(keys)
    sql:str = f"INSERT INTO `{table}`(`{flds}`) VALUES({qmarks})"
    return postprocess(sql, vals)

def updaterecord(table:str,**kwargs)->bool:
    keys:list = list(kwargs.keys())
    vals:list = list(kwargs.values())
    flds:list = []
    newvals:list = []
    for i in range(1,len(keys)):
        flds.append("`"+keys[i]+"`=?")
        newvals.append(vals[i])
    fld:str = ",".join(flds)
    sql:str = f"UPDATE `{table}` SET {fld} WHERE `{keys[0]}`=? "
    return postprocess(sql, newvals + [vals[0]])

def get_attended()->list:
    sql:str = ("SELECT * FROM `devfest` WHERE `attended`=1 "
               "ORDER BY `lastname` ASC, `firstname` ASC")
    return getprocess(sql, [])

def get_attendees(role_filter:str = "all", sort_key:str = "id_desc")->list:
    order_clause:str = ROLE_SORT_ORDERS.get(sort_key, ROLE_SORT_ORDERS["id_desc"])
    if role_filter in ("speaker", "volunteer", "participant"):
        sql:str = f"SELECT * FROM `devfest` WHERE `role`=? ORDER BY {order_clause}"
        return getprocess(sql, [role_filter])
    sql:str = f"SELECT * FROM `devfest` ORDER BY {order_clause}"
    return getprocess(sql, [])
