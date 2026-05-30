import sqlite3
from model import Order, Trip
from typing import List, Optional


class OrderRepository:
    def __init__(self, conn):
        self.conn = conn

    def add(self, order: Order) -> None:
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO orders (order_id, weight, cbm, store_id)
            VALUES (?, ?, ?, ?)
            """, (order.order_id, order.weight, order.cbm, order.store_id))

        # delete existing allocations for this order
        cursor.execute("""
            DELETE FROM allocation WHERE order_id = ?
            """, (order.order_id,))

        # save new allocations to allocation table
        for trip_id, allocation in order._allocations.items():
            cursor.execute("""
                INSERT OR REPLACE INTO allocation (order_id, trip_id,
                assigned_weight, assigned_cbm)
                VALUES (?, ?, ?, ?)
                """, (order.order_id, trip_id,
                      allocation['weight'], allocation['cbm']))

    def get(self, order_id: str) -> Order:
        # Fetch order basic info from orders table
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM orders WHERE order_id = ?
            """, (order_id,))
        order = cursor.fetchone()
        if order is None:
            return None

        result = Order(order_id=order[0], weight=order[1],
                       cbm=order[2], store_id=order[3])

        # Fetch allocations from allocation table
        # and populate _allocations dict
        cursor.execute("""
            SELECT * FROM allocation WHERE order_id = ?
            """, (order_id,))
        allocations = cursor.fetchall()
        result._allocations = {trip_id: {'weight': weight, 'cbm': cbm}
                               for _, trip_id, weight, cbm in allocations}
        return result


class TripRepository:
    def __init__(self, conn):
        self.conn = conn

    def add(self, trip: Trip) -> None:
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO trips (trip_id, weight, cbm)
            VALUES (?, ?, ?)
            """, (trip.trip_id, trip.weight, trip.cbm))

        # delete existing allocations for this trip
        cursor.execute("""
            DELETE FROM allocation WHERE trip_id = ?
            """, (trip.trip_id,))

        # save new allocations to allocation table
        for order_id, allocation in trip._allocations.items():
            cursor.execute("""
                INSERT OR REPLACE INTO allocation (order_id, trip_id,
                assigned_weight, assigned_cbm)
                VALUES (?, ?, ?, ?)
                """, (order_id, trip.trip_id,
                      allocation['weight'], allocation['cbm']))

    def get(self, trip_id: str) -> Trip:
        # Fetch trip basic info from trips table
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM trips WHERE trip_id = ?
            """, (trip_id,))
        trip_row = cursor.fetchone()
        if trip_row is None:
            return None

        result = Trip(trip_id=trip_row[0], weight=trip_row[1], cbm=trip_row[2])

        # Fetch allocations from allocation table
        # and populate _allocations dict
        cursor.execute("""
            SELECT * FROM allocation WHERE trip_id = ?
            """, (trip_id,))
        allocations = cursor.fetchall()
        result._allocations = {order_id: {'weight': weight, 'cbm': cbm}
                               for order_id, _, weight, cbm in allocations}
        return result


class FakeOrderRepository:
    def __init__(self, orders: List[Order]):
        self._orders = orders

    def add(self, order: Order) -> None:
        self._orders.append(order)

    def get(self, order_id: str) -> Order:
        for order in self._orders:
            if order.order_id == order_id:
                return order
        return None


class FakeTripRepository:
    def __init__(self, trips: List[Trip]):
        self._trips = trips

    def add(self, trip: Trip) -> None:
        self._trips.append(trip)

    def get(self, trip_id: str) -> Trip:
        for trip in self._trips:
            if trip.trip_id == trip_id:
                return trip
        return None
