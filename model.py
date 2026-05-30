from typing import List, Dict, Optional


class OverCapacityError(Exception):
    pass


class InvalidOrderStateError(Exception):
    pass


class Order:
    def __init__(self, order_id: str,
                 weight: float, cbm: float, store_id: str):
        self.order_id = order_id
        self.weight = weight
        self.cbm = cbm
        self.store_id = store_id
        # {trip_id: {'weight': float, 'cbm': float}}
        self._allocations: Dict[str, dict] = {}

    @property
    def remaining_weight(self) -> float:
        return self.weight - sum(order['weight']
                                 for order in self._allocations.values())

    @property
    def remaining_cbm(self) -> float:
        return self.cbm - sum(order['cbm']
                              for order in self._allocations.values())

    @property
    def status(self) -> str:
        if (self.remaining_weight == self.weight
                and self.remaining_cbm == self.cbm):
            return 'PENDING'
        elif self.remaining_weight == 0 and self.remaining_cbm == 0:
            return 'ALLOCATED'
        else:
            return 'PARTIAL'

    def allocate(self, trip_id: str, weight: float, cbm: float) -> None:
        # Check status
        if self.status == 'ALLOCATED':
            raise InvalidOrderStateError("Order is fully allocated")

        # Add checking remaining weight and cbm before allocation
        # Raise an error if the allocation exceeds the remaining capacity
        if weight <= 0 or cbm <= 0:
            raise ValueError("greater than zero")
        # Check remaining weight and cbm before allocation
        # Raise an error if the allocation exceeds the remaining capacity
        if weight > self.remaining_weight or cbm > self.remaining_cbm:
            raise OverCapacityError

        # Update the allocation for this trip
        # If the trip already has an allocation, update the weight and cbm
        # Otherwise, add a new allocation for this trip
        if trip_id in self._allocations:
            self._allocations[trip_id]['weight'] += weight
            self._allocations[trip_id]['cbm'] += cbm
        else:
            self._allocations[trip_id] = {'weight': weight, 'cbm': cbm}

    def deallocate(self, trip_id: str) -> None:
        try:
            self._allocations.pop(trip_id)
        except KeyError:
            pass


class Trip:
    def __init__(self, trip_id: str,
                 weight: Optional[float] = 0,
                 cbm: Optional[float] = 0):
        self.trip_id = trip_id
        self.weight = weight
        self.cbm = cbm
        # {order_id: {'weight': float, 'cbm': float}}
        self._allocations: Dict[str, dict] = {}

    @property
    def trip_weight(self) -> float:
        return self.weight + sum(order['weight'] for
                                 order in self._allocations.values())

    @property
    def trip_cbm(self) -> float:
        return self.cbm + sum(order['cbm'] for
                              order in self._allocations.values())

    def allocate(self, order_id: str,
                 weight: Optional[float] = None,
                 cbm: Optional[float] = None) -> None:
        # Check if the order is already allocated to this trip
        # Adding amount if the order is already allocated
        if order_id in self._allocations:
            self._allocations[order_id]['weight'] += weight
            self._allocations[order_id]['cbm'] += cbm
        else:
            self._allocations[order_id] = {'weight': weight, 'cbm': cbm}

    def deallocate(self, order_id: str) -> None:
        try:
            self._allocations.pop(order_id)
        except KeyError:
            pass


def allocate_order_to_trip(order: Order, trip: Trip,
                           weight: Optional[float] = None,
                           cbm: Optional[float] = None) -> None:
    allocated_weight = order.remaining_weight if weight is None else weight
    allocated_cbm = order.remaining_cbm if cbm is None else cbm

    order.allocate(trip.trip_id, allocated_weight, allocated_cbm)
    trip.allocate(order.order_id, allocated_weight, allocated_cbm)


def deallocate_order_from_trip(order: Order, trip: Trip) -> None:
    order.deallocate(trip.trip_id)
    trip.deallocate(order.order_id)
