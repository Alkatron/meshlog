#!/usr/bin/env python3

import meshtastic
import meshtastic.serial_interface
from pubsub import pub
import csv
from datetime import datetime
import time
import math

filename = "meshtastic_car_log.csv"

# Set per evitare duplicati
seen_nodes = set()

# Crea file se non esiste
try:
    with open(filename, 'x', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([
            "timestamp",
            "node_id",
            "long_name",
            "short_name",
            "rssi",
            "snr",
            "hop_count",
            "channel",
            "node_lat",
            "node_lon",
            "my_lat",
            "my_lon",
            "distance_m"
        ])
except FileExistsError:
    pass


def haversine(lat1, lon1, lat2, lon2):
    R = 6371000
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
    return 2 * R * math.atan2(math.sqrt(a), math.sqrt(1-a))


def onReceive(packet, interface):
    if "fromId" not in packet:
        return

    my_id = interface.myInfo.my_node_num
    from_id = packet.get("fromId")

    # ❌ Non loggare se stesso
    if int(from_id[1:],16) == my_id:
        return

    # ❌ Evita duplicati
    #if from_id in seen_nodes:
        #return

    seen_nodes.add(from_id)

    rssi = packet.get("rxRssi")
    snr = packet.get("rxSnr")
    hop_count = packet.get("hopLimit")
    channel = packet.get("channel")

    node = interface.nodes.get(from_id, {})
    long_name = node.get("user", {}).get("longName", "")
    short_name = node.get("user", {}).get("shortName", "")

    position = packet.get("decoded", {}).get("position", {})
    node_lat = position.get("latitude")
    node_lon = position.get("longitude")

    myinfo = interface.getMyNodeInfo()
    my_position = myinfo.get("position", {})
    my_lat = my_position.get("latitude")
    my_lon = my_position.get("longitude")

    distance = None
    if node_lat and node_lon and my_lat and my_lon:
        distance = round(haversine(my_lat, my_lon, node_lat, node_lon), 1)

    timestamp = datetime.now().isoformat()

    with open(filename, 'a', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([
            timestamp,
            from_id,
            long_name,
            short_name,
            rssi,
            snr,
            hop_count,
            channel,
            node_lat,
            node_lon,
            my_lat,
            my_lon,
            distance
        ])

    print(f"NUOVO NODO: {from_id} | RSSI {rssi} | Hop {hop_count} | Ch {channel}")


pub.subscribe(onReceive, "meshtastic.receive")

interface = meshtastic.serial_interface.SerialInterface()

print("🚗 Car Logger PRO attivo... CTRL+C per uscire")

while True:
    time.sleep(1)