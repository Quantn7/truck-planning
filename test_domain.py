from model import Trip, Order, allocate_order_to_trip, \
    deallocate_order_from_trip, \
    OverCapacityError, InvalidOrderStateError
import pytest


def make_trip_and_order(trip_weight, trip_cbm, order_weight, order_cbm):
    return (Order(order_id='O-001', weight=order_weight,
                  cbm=order_cbm, store_id='S-001'),
            Trip(trip_id='T-001', weight=trip_weight, cbm=trip_cbm))


def test_trip_can_allocate_full_order():
    order, trip = make_trip_and_order(trip_weight=0, trip_cbm=0,
                                      order_weight=100, order_cbm=250)

    allocate_order_to_trip(order, trip)

    assert trip.trip_weight == 100
    assert trip.trip_cbm == 250
    assert order.remaining_weight == 0
    assert order.remaining_cbm == 0


def test_trip_can_allocate_partial_order():
    order, trip = make_trip_and_order(trip_weight=0, trip_cbm=0,
                                      order_weight=100, order_cbm=250)

    allocate_order_to_trip(order, trip, weight=60, cbm=120)

    assert trip.trip_weight == 60
    assert trip.trip_cbm == 120
    assert order.remaining_weight == 40
    assert order.remaining_cbm == 130


def test_trip_cannot_allocate_more_than_remaining_capacity():
    order, trip = make_trip_and_order(trip_weight=0, trip_cbm=0,
                                      order_weight=100, order_cbm=250)

    with pytest.raises(OverCapacityError):
        allocate_order_to_trip(order, trip, weight=150, cbm=300)


def test_cannot_allocate_order_to_trip_with_negative_amount():
    order, trip = make_trip_and_order(trip_weight=0, trip_cbm=0,
                                      order_weight=100, order_cbm=250)

    with pytest.raises(ValueError, match="greater than zero"):
        allocate_order_to_trip(order, trip, weight=-10, cbm=20)


def test_allocate_same_order_multiple_times_to_same_trip():
    order, trip = make_trip_and_order(trip_weight=0, trip_cbm=0,
                                      order_weight=100, order_cbm=250)

    # First allocation
    allocate_order_to_trip(order, trip, weight=60, cbm=120)

    # Second allocation
    allocate_order_to_trip(order, trip)

    assert trip.trip_weight == 100
    assert trip.trip_cbm == 250
    assert order.remaining_weight == 0
    assert order.remaining_cbm == 0


def test_cannot_allocate_fully_allocated_order():
    order, trip = make_trip_and_order(trip_weight=0, trip_cbm=0,
                                      order_weight=100, order_cbm=250)
    second_trip = Trip('T-002')
    allocate_order_to_trip(order, trip)

    # Make sure order is fully allocated
    # before attempting to allocate to a different trip
    assert order.remaining_weight == 0
    assert order.remaining_cbm == 0

    # raise error because order is already allocated to trip
    # cannot allocate full allocated order to a different trip
    with pytest.raises(InvalidOrderStateError,
                       match='Order is fully allocated'):
        allocate_order_to_trip(order, second_trip)


def test_allocate_partial_order_to_different_trips():
    order, trip = make_trip_and_order(trip_weight=0, trip_cbm=0,
                                      order_weight=100, order_cbm=250)
    second_trip = Trip('T-002')
    allocate_order_to_trip(order, trip, weight=60, cbm=120)

    # Allocate partial order to different trip
    allocate_order_to_trip(order, second_trip, weight=40, cbm=130)

    assert trip.trip_weight == 60
    assert trip.trip_cbm == 120
    assert second_trip.trip_weight == 40
    assert second_trip.trip_cbm == 130
    assert order.status == 'ALLOCATED'


def test_cannot_allocate_over_remaining_after_partial_allocation():
    order, trip = make_trip_and_order(trip_weight=0, trip_cbm=0,
                                      order_weight=100, order_cbm=250)
    second_trip = Trip('T-002')
    allocate_order_to_trip(order, trip, weight=60, cbm=120)

    # Cannot allocate more than remaining weight/cbm after partial allocation
    with pytest.raises(OverCapacityError):
        allocate_order_to_trip(order, second_trip, weight=50, cbm=130)


def test_cannot_allocate_zero_value():
    order, trip = make_trip_and_order(trip_weight=0, trip_cbm=0,
                                      order_weight=100, order_cbm=250)

    with pytest.raises(ValueError, match='greater than zero'):
        allocate_order_to_trip(order, trip, weight=0, cbm=0)


def test_trip_can_deallocate_order():
    order, trip = make_trip_and_order(trip_weight=30, trip_cbm=50,
                                      order_weight=100, order_cbm=250)

    allocate_order_to_trip(order, trip)
    deallocate_order_from_trip(order, trip)

    assert trip.trip_weight == 30
    assert trip.trip_cbm == 50
    assert order.remaining_cbm == 250
    assert order.remaining_weight == 100
    assert order.status == 'PENDING'


def test_trip_can_only_deallocate_allocated_order():
    order, trip = make_trip_and_order(trip_weight=30, trip_cbm=50,
                                      order_weight=100, order_cbm=250)

    deallocate_order_from_trip(order, trip)

    assert trip.trip_weight == 30
    assert trip.trip_cbm == 50


def test_deallocate_one_trip_from_multi_allocated_orders():
    order, trip = make_trip_and_order(trip_weight=0, trip_cbm=0,
                                      order_weight=100, order_cbm=250)
    second_trip = Trip('T-002')
    allocate_order_to_trip(order, trip, weight=60, cbm=140)
    allocate_order_to_trip(order, second_trip, weight=40, cbm=110)

    assert trip.trip_weight == 60
    assert trip.trip_cbm == 140
    assert second_trip.trip_weight == 40
    assert second_trip.trip_cbm == 110
    assert order.remaining_cbm == 0
    assert order.remaining_weight == 0
    assert order.status == 'ALLOCATED'

    deallocate_order_from_trip(order, trip)

    assert trip.trip_weight == 0
    assert trip.trip_cbm == 0
    assert second_trip.trip_weight == 40
    assert second_trip.trip_cbm == 110
    assert order.remaining_cbm == 140
    assert order.remaining_weight == 60
    assert order.status == 'PARTIAL'


def test_can_reallocate_after_deallocation():
    order, trip = make_trip_and_order(trip_weight=0, trip_cbm=0,
                                      order_weight=100, order_cbm=250)

    allocate_order_to_trip(order, trip)
    deallocate_order_from_trip(order, trip)
    allocate_order_to_trip(order, trip, weight=30, cbm=70)

    assert order.remaining_cbm == 180
    assert order.remaining_weight == 70
    assert order.status == 'PARTIAL'
