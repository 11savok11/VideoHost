"""
Subscription service for managing subscription operations.

This module provides business logic for subscription creation, deletion,
sponsor upgrades/downgrades, and status checking.
"""

from typing import Optional, List, Dict, Any
from app import db
from app.models import Subscription, User, Channel


class SubscriptionService:
    """Manages subscription operations."""
    
    @staticmethod
    def subscribe(user: User, channel: Channel, is_sponsor: bool = False) -> Subscription:
        """
        Create a new subscription.
        
        Args:
            user: The user subscribing
            channel: The channel to subscribe to
            is_sponsor: Whether this is a sponsor-level subscription
            
        Returns:
            Subscription: The created subscription
            
        Raises:
            ValueError: If user is already subscribed or trying to subscribe to own channel
        """
        # Check if user is trying to subscribe to their own channel
        if channel.author_id == user.id:
            raise ValueError("Cannot subscribe to your own channel")
        
        # Check if already subscribed
        existing = Subscription.query.filter_by(
            user_id=user.id,
            channel_id=channel.id
        ).first()
        
        if existing:
            raise ValueError("Already subscribed to this channel")
        
        # Create subscription
        subscription = Subscription(
            user_id=user.id,
            channel_id=channel.id,
            is_sponsor=is_sponsor
        )
        
        db.session.add(subscription)
        db.session.commit()
        
        return subscription
    
    @staticmethod
    def unsubscribe(user: User, channel: Channel) -> bool:
        """
        Remove a subscription.
        
        Args:
            user: The user unsubscribing
            channel: The channel to unsubscribe from
            
        Returns:
            bool: True if unsubscribed successfully
            
        Raises:
            ValueError: If subscription not found
        """
        subscription = Subscription.query.filter_by(
            user_id=user.id,
            channel_id=channel.id
        ).first()
        
        if not subscription:
            raise ValueError("Subscription not found")
        
        db.session.delete(subscription)
        db.session.commit()
        
        return True
    
    @staticmethod
    def upgrade_to_sponsor(user: User, channel: Channel) -> Subscription:
        """
        Upgrade a regular subscription to sponsor level.
        
        Args:
            user: The user upgrading
            channel: The channel to upgrade subscription for
            
        Returns:
            Subscription: The updated subscription
            
        Raises:
            ValueError: If subscription not found or already a sponsor
        """
        subscription = Subscription.query.filter_by(
            user_id=user.id,
            channel_id=channel.id
        ).first()
        
        if not subscription:
            raise ValueError("Must be subscribed before upgrading to sponsor")
        
        if subscription.is_sponsor:
            raise ValueError("Already a sponsor of this channel")
        
        subscription.is_sponsor = True
        db.session.commit()
        
        return subscription
    
    @staticmethod
    def downgrade_from_sponsor(user: User, channel: Channel) -> Subscription:
        """
        Downgrade a sponsor subscription to regular level.
        
        Args:
            user: The user downgrading
            channel: The channel to downgrade subscription for
            
        Returns:
            Subscription: The updated subscription
            
        Raises:
            ValueError: If subscription not found or not a sponsor
        """
        subscription = Subscription.query.filter_by(
            user_id=user.id,
            channel_id=channel.id
        ).first()
        
        if not subscription:
            raise ValueError("Subscription not found")
        
        if not subscription.is_sponsor:
            raise ValueError("Not a sponsor of this channel")
        
        subscription.is_sponsor = False
        db.session.commit()
        
        return subscription
    
    @staticmethod
    def is_subscribed(user: User, channel: Channel) -> bool:
        """
        Check if user is subscribed to a channel.
        
        Args:
            user: The user to check
            channel: The channel to check
            
        Returns:
            bool: True if subscribed, False otherwise
        """
        subscription = Subscription.query.filter_by(
            user_id=user.id,
            channel_id=channel.id
        ).first()
        
        return subscription is not None
    
    @staticmethod
    def is_sponsor(user: User, channel: Channel) -> bool:
        """
        Check if user is a sponsor of a channel.
        
        Args:
            user: The user to check
            channel: The channel to check
            
        Returns:
            bool: True if sponsor, False otherwise
        """
        subscription = Subscription.query.filter_by(
            user_id=user.id,
            channel_id=channel.id
        ).first()
        
        return subscription is not None and subscription.is_sponsor
    
    @staticmethod
    def get_user_subscriptions(user: User, sponsors_only: bool = False) -> List[Subscription]:
        """
        Get all subscriptions for a user.
        
        Args:
            user: The user to get subscriptions for
            sponsors_only: If True, only return sponsor subscriptions
            
        Returns:
            List[Subscription]: List of subscriptions
        """
        query = Subscription.query.filter_by(user_id=user.id)
        
        if sponsors_only:
            query = query.filter_by(is_sponsor=True)
        
        return query.order_by(Subscription.created_at.desc()).all()
    
    @staticmethod
    def get_channel_subscribers(channel: Channel, sponsors_only: bool = False) -> List[Subscription]:
        """
        Get all subscribers for a channel.
        
        Args:
            channel: The channel to get subscribers for
            sponsors_only: If True, only return sponsor subscriptions
            
        Returns:
            List[Subscription]: List of subscriptions
        """
        query = Subscription.query.filter_by(channel_id=channel.id)
        
        if sponsors_only:
            query = query.filter_by(is_sponsor=True)
        
        return query.order_by(Subscription.created_at.desc()).all()
    
    @staticmethod
    def to_dict(subscription: Subscription, include_channel: bool = True, include_user: bool = False) -> Dict[str, Any]:
        """
        Convert a subscription to a dictionary representation.
        
        Args:
            subscription: The subscription to convert
            include_channel: Whether to include channel details
            include_user: Whether to include user details
            
        Returns:
            dict: Subscription data as dictionary
        """
        data = {
            'id': subscription.id,
            'user_id': subscription.user_id,
            'channel_id': subscription.channel_id,
            'is_sponsor': subscription.is_sponsor,
            'created_at': subscription.created_at.isoformat()
        }
        
        if include_channel and subscription.channel:
            data['channel'] = {
                'id': subscription.channel.id,
                'name': subscription.channel.name,
                'description': subscription.channel.description,
                'author_id': subscription.channel.author_id
            }
        
        if include_user and subscription.user:
            data['user'] = {
                'id': subscription.user.id,
                'username': subscription.user.username
            }
        
        return data
