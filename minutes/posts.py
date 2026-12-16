import os

import requests

from errors import Stop
from formatter import format_discord_message


def call(method,url,body):

    try:
        return requests.request(method,url,json=body,timeout=30)
    except requests.RequestException:
        raise Stop("discord failed") from None




def send(db,meeting):

    url=os.getenv("DISCORD", "")

    if not url:
        return


    url=url.replace("/api/webhooks/","/api/v10/webhooks/")

    key={"_id": meeting["_id"]}

    people=meeting["attendees"]+[meeting["approver"]]
    members=list(db.members.find({"_id":{"$in":people}}))

    report=db.reports.find_one({"meeting":meeting["_id"]})


    site=os.getenv("SITE","http://localhost:8000")
    body =format_discord_message(meeting,members,report,site)



    if meeting["discord"]:
        reply=call("PATCH",f"{url}/messages/{meeting['discord']}",{"embeds": body["embeds"]})

        if reply.ok:
            return

        if reply.status_code not in [403,404]:
            raise Stop("discord failed")

        db.meetings.update_one(key,{"$set":{"discord":None}})



    reply=call("POST",url+"?wait=true",body)


    if reply.status_code==404:
        raise Stop("discord 404",True)

    if not reply.ok:
        raise Stop("discord failed")

    
    db.meetings.update_one(key,{"$set":{"discord":reply.json()["id"]}})
