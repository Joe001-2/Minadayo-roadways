from datetime import datetime, timedelta
from app.firebase_db import query_rides_by_destination

def find_matching_rides(destination: str, departure_time: datetime, time_window_minutes: int = 30):
    """
    Find rides with same destination within time window
    time_window_minutes: how many minutes before and after departure_time to search
    """
    time_start = departure_time - timedelta(minutes=time_window_minutes)
    time_end = departure_time + timedelta(minutes=time_window_minutes)
    
    matching_rides = query_rides_by_destination(destination, time_start, time_end)
    
    # Filter by:
    # - Status is pending or confirmed
    # - Has available seats
    # - Not created by same user
    filtered_rides = [
        ride for ride in matching_rides
        if ride.get("status") in ["pending", "confirmed"] and
        ride.get("available_seats", 0) > 0
    ]
    
    return filtered_rides

def calculate_ride_compatibility(ride1: dict, ride2: dict) -> float:
    """
    Calculate compatibility score between two rides (0-1)
    Higher score = better match
    """
    score = 0
    
    # Same destination (already filtered, but just in case)
    if ride1.get("destination") == ride2.get("destination"):
        score += 0.3
    
    # Time proximity (within 30 minutes gets full score)
    time_diff = abs(
        datetime.fromisoformat(ride1.get("departure_time")) -
        datetime.fromisoformat(ride2.get("departure_time"))
    )
    if time_diff <= timedelta(minutes=30):
        score += 0.4
    elif time_diff <= timedelta(minutes=60):
        score += 0.2
    
    # Available seats
    if ride2.get("available_seats", 0) > 0:
        score += 0.3
    
    return min(score, 1.0)

def sort_rides_by_compatibility(rides: list, reference_ride: dict) -> list:
    """Sort rides by compatibility score"""
    rides_with_scores = [
        (ride, calculate_ride_compatibility(reference_ride, ride))
        for ride in rides
    ]
    return sorted(rides_with_scores, key=lambda x: x[1], reverse=True)
