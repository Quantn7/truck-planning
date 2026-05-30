import sqlite3
import pytest
from model import Order, Trip, deallocate_order_from_trip, \
    allocate_order_to_trip
from repository import OrderRepository, TripRepository


@pytest.fixture(scope='function')
def in_memory_db():
    conn = sqlite3.connect(':memory:')
    cursor = conn.cursor()

    cursor.executescript("""
        DROP TABLE IF EXISTS orders;
        DROP TABLE IF EXISTS trips;
        DROP TABLE IF EXISTS allocation;

        CREATE TABLE orders (
            order_id TEXT PRIMARY KEY,
            weight REAL NOT NULL,
            cbm REAL NOT NULL,
            store_id TEXT NOT NULL
            );

        CREATE TABLE trips (
            trip_id TEXT PRIMARY KEY,
            weight REAL DEFAULT 0,
            cbm REAL DEFAULT 0
            );

        CREATE TABLE allocation (
            order_id TEXT,
            trip_id TEXT,
            assigned_weight REAL NOT NULL,
            assigned_cbm REAL NOT NULL,
            PRIMARY KEY (order_id, trip_id),
            FOREIGN KEY (order_id) REFERENCES orders(order_id),
            FOREIGN KEY (trip_id) REFERENCES trips(trip_id)
            );
        """)

    conn.commit()

    yield conn

    # --- TEARDOWN ---
    conn.close()


def insert_order(cursor, order_id, weight, cbm, store_id):
    cursor.execute("""
        INSERT INTO orders (order_id, weight, cbm, store_id)
        VALUES (?, ?, ?, ?)
        """, (order_id, weight, cbm, store_id))


def insert_allocation(cursor, order_id, trip_id, weight, cbm):
    cursor.execute("""
        INSERT INTO allocation (order_id, trip_id,
                                assigned_weight, assigned_cbm)
        VALUES (?, ?, ?, ?)
        """, (order_id, trip_id, weight, cbm))


def test_order_repository_can_add_new_order(in_memory_db):
    # Arrange: Create order repo and order to add
    order_repo = OrderRepository(in_memory_db)
    order = Order('O-001', weight=10.0, cbm=5.0, store_id='ST-001')
    order_info = (order.order_id, order.weight, order.cbm, order.store_id)

    # Act: Add order to repository, connection commit
    order_repo.add(order)
    in_memory_db.commit()

    # Assert: SQL command to get order information matches expected
    cursor = in_memory_db.cursor()
    cursor.execute('SELECT * FROM orders WHERE order_id = ?', ('O-001',))
    result = cursor.fetchone()

    assert result == order_info


def test_order_repo_can_add_order_with_allocation(in_memory_db):
    # Arrange: Create order repo and order to add
    order_repo = OrderRepository(in_memory_db)
    order = Order('O-001', weight=20.0, cbm=50.0, store_id='ST-001')
    trip1, trip2 = Trip('T-001'), Trip('T-002')
    allocate_order_to_trip(order, trip1, 12.0, 30.0)
    allocate_order_to_trip(order, trip2, 8.0, 20.0)

    # Act: Add order with allocation to repository, connection commit
    order_repo.add(order)
    in_memory_db.commit()

    # Assert: Order and allocations are saved correctly
    # Check allocations
    cursor = in_memory_db.cursor()
    cursor.execute('SELECT * FROM allocation WHERE order_id = ?', ('O-001',))
    results = cursor.fetchall()

    assert len(results) == 2
    assert results[0] == ('O-001', 'T-001', 12.0, 30.0)
    assert results[1] == ('O-001', 'T-002', 8.0, 20.0)


def test_order_repo_can_add_order_after_deallocated(in_memory_db):
    # Arrange: Create order repo and order to add
    order_repo = OrderRepository(in_memory_db)
    order = Order('O-001', weight=20.0, cbm=50.0, store_id='ST-001')
    trip1, trip2 = Trip('T-001'), Trip('T-002')
    allocate_order_to_trip(order, trip1, 12.0, 30.0)
    allocate_order_to_trip(order, trip2, 8.0, 20.0)

    order_repo.add(order)
    in_memory_db.commit()

    # Act: deallocate and re-add
    deallocate_order_from_trip(order, trip1)
    order_repo.add(order)
    in_memory_db.commit()

    # Assert: Order and allocations are saved correctly
    cursor = in_memory_db.cursor()
    cursor.execute('SELECT * FROM allocation WHERE order_id = ?', ('O-001',))
    results = cursor.fetchall()

    assert len(results) == 1
    assert results[0] == ('O-001', 'T-002', 8.0, 20.0)


def test_order_repo_can_get_order(in_memory_db):
    # Arrange: Create order repo and order to add
    order_repo = OrderRepository(in_memory_db)
    order = Order('O-001', weight=20.0, cbm=50.0, store_id='ST-001')
    trip1, trip2 = Trip('T-001'), Trip('T-002')
    allocate_order_to_trip(order, trip1, 12.0, 30.0)
    allocate_order_to_trip(order, trip2, 8.0, 20.0)
    order_repo.add(order)
    in_memory_db.commit()

    # Act: Get order from repo
    retrieved_order = order_repo.get('O-001')

    # Assert: Retrieved order matches the added order
    assert order.remaining_cbm == 0.0
    assert order.remaining_weight == 0.0
    assert retrieved_order.order_id == order.order_id
    assert retrieved_order._allocations == order._allocations


def test_order_repo_returns_none_for_invalid_order(in_memory_db):
    # Arrange: Create order repo
    order_repo = OrderRepository(in_memory_db)

    # Act: Get order from repo
    retrieved_order = order_repo.get('O-001')

    # Assert: Retrieved order is None
    assert retrieved_order is None


def test_get_order_with_no_allocation_returns_empty_dict(in_memory_db):
    # Arrange: Create order repo and order to add
    order_repo = OrderRepository(in_memory_db)
    order = Order('O-001', weight=20.0, cbm=50.0, store_id='ST-001')
    order_repo.add(order)
    in_memory_db.commit()

    # Act: Get order from repo
    retrieved_order = order_repo.get('O-001')

    # Assert: Retrieved order matches the added order
    assert retrieved_order._allocations == {}


def test_trip_repository_can_add_new_trip(in_memory_db):
    # Arrange: Create trip repo and trip to add
    trip_repo = TripRepository(in_memory_db)
    trip = Trip('T-001', weight=100.0, cbm=250.0)
    trip_info = (trip.trip_id, trip.weight, trip.cbm)

    # Act: Add trip to repository, connection commit
    trip_repo.add(trip)
    in_memory_db.commit()

    # Assert: SQL command to get trip information matches expected
    cursor = in_memory_db.cursor()
    cursor.execute('SELECT * FROM trips WHERE trip_id = ?', ('T-001',))
    result = cursor.fetchone()

    assert result == trip_info


def test_trip_repo_can_add_trip_with_allocation(in_memory_db):
    # Arrange: Create trip repo and trip to add
    trip_repo = TripRepository(in_memory_db)
    trip = Trip('T-001', weight=100.0, cbm=250.0)
    order1 = Order('O-001', weight=20.0, cbm=50.0, store_id='ST-001')
    order2 = Order('O-002', weight=30.0, cbm=80.0, store_id='ST-001')
    allocate_order_to_trip(order1, trip, 20.0, 50.0)
    allocate_order_to_trip(order2, trip, 30.0, 80.0)

    # Act: Add trip with allocation to repository, connection commit
    trip_repo.add(trip)
    in_memory_db.commit()

    # Assert: Trip and allocations are saved correctly
    # Check allocations
    cursor = in_memory_db.cursor()
    cursor.execute('SELECT * FROM allocation WHERE trip_id = ?', ('T-001',))
    results = cursor.fetchall()

    assert len(results) == 2
    # Allocation table has order_id, trip_id, assigned_weight, assigned_cbm
    assert ('O-001', 'T-001', 20.0, 50.0) in results
    assert ('O-002', 'T-001', 30.0, 80.0) in results


def test_trip_repo_can_add_trip_after_deallocated(in_memory_db):
    # Arrange: Create trip repo and trip to add
    trip_repo = TripRepository(in_memory_db)
    trip = Trip('T-001', weight=100.0, cbm=250.0)
    order1 = Order('O-001', weight=20.0, cbm=50.0, store_id='ST-001')
    order2 = Order('O-002', weight=30.0, cbm=80.0, store_id='ST-001')
    allocate_order_to_trip(order1, trip, 20.0, 50.0)
    allocate_order_to_trip(order2, trip, 30.0, 80.0)

    trip_repo.add(trip)
    in_memory_db.commit()

    # Act: deallocate and re-add
    deallocate_order_from_trip(order1, trip)
    trip_repo.add(trip)
    in_memory_db.commit()

    # Assert: Trip and allocations are saved correctly
    cursor = in_memory_db.cursor()
    cursor.execute('SELECT * FROM allocation WHERE trip_id = ?', ('T-001',))
    results = cursor.fetchall()

    assert len(results) == 1
    assert results[0] == ('O-002', 'T-001', 30.0, 80.0)


def test_trip_repo_can_get_trip(in_memory_db):
    # Arrange: Create trip repo and trip to add
    trip_repo = TripRepository(in_memory_db)
    trip = Trip('T-001', weight=100.0, cbm=250.0)
    order1 = Order('O-001', weight=20.0, cbm=50.0, store_id='ST-001')
    order2 = Order('O-002', weight=30.0, cbm=80.0, store_id='ST-001')
    allocate_order_to_trip(order1, trip, 20.0, 50.0)
    allocate_order_to_trip(order2, trip, 30.0, 80.0)
    trip_repo.add(trip)
    in_memory_db.commit()

    # Act: Get trip from repo
    retrieved_trip = trip_repo.get('T-001')

    # Assert: Retrieved trip matches the added trip
    assert retrieved_trip.trip_id == trip.trip_id
    assert retrieved_trip.weight == trip.weight
    assert retrieved_trip.cbm == trip.cbm
    assert retrieved_trip._allocations == trip._allocations


def test_trip_repo_returns_none_for_invalid_trip(in_memory_db):
    # Arrange: Create trip repo
    trip_repo = TripRepository(in_memory_db)

    # Act: Get trip from repo
    retrieved_trip = trip_repo.get('T-001')

    # Assert: Retrieved trip is None
    assert retrieved_trip is None


def test_get_trip_with_no_allocation_returns_empty_dict(in_memory_db):
    # Arrange: Create trip repo and trip to add
    trip_repo = TripRepository(in_memory_db)
    trip = Trip('T-001', weight=100.0, cbm=250.0)
    trip_repo.add(trip)
    in_memory_db.commit()

    # Act: Get trip from repo
    retrieved_trip = trip_repo.get('T-001')

    # Assert: Retrieved trip matches the added trip
    assert retrieved_trip._allocations == {}
