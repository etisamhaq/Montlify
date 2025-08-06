#!/usr/bin/env python
"""
Script to clear Redis cache to resolve rate limiting issues
"""
import os
import sys
import django

# Setup Django
sys.path.insert(0, '/app')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django.core.cache import cache
from django.conf import settings
import redis

def clear_all_cache():
    """Clear all Redis cache entries"""
    try:
        # Method 1: Using Django cache
        cache.clear()
        print("✓ Django cache cleared successfully")
        
        # Method 2: Direct Redis connection for complete flush
        redis_url = os.getenv('REDIS_URL', 'redis://127.0.0.1:6379/1')
        r = redis.from_url(redis_url)
        r.flushdb()
        print("✓ Redis database flushed successfully")
        
        # Also clear Celery broker if using Redis
        broker_url = os.getenv('CELERY_BROKER_URL', 'redis://127.0.0.1:6379/0')
        if 'redis' in broker_url:
            r_broker = redis.from_url(broker_url)
            r_broker.flushdb()
            print("✓ Celery broker cache cleared successfully")
            
    except Exception as e:
        print(f"✗ Error clearing cache: {e}")
        return False
    
    return True

def clear_rate_limit_cache():
    """Clear only rate limit related cache entries"""
    try:
        redis_url = os.getenv('REDIS_URL', 'redis://127.0.0.1:6379/1')
        r = redis.from_url(redis_url)
        
        # Find and delete all rate limit keys
        count = 0
        for key in r.scan_iter(match="*rate_limit:*"):
            r.delete(key)
            count += 1
        
        print(f"✓ Cleared {count} rate limit cache entries")
        
    except Exception as e:
        print(f"✗ Error clearing rate limit cache: {e}")
        return False
    
    return True

def show_cache_stats():
    """Show current cache statistics"""
    try:
        redis_url = os.getenv('REDIS_URL', 'redis://127.0.0.1:6379/1')
        r = redis.from_url(redis_url)
        
        info = r.info()
        print("\nRedis Cache Statistics:")
        print(f"- Used memory: {info.get('used_memory_human', 'N/A')}")
        print(f"- Total keys: {r.dbsize()}")
        
        # Count rate limit keys
        rate_limit_keys = list(r.scan_iter(match="*rate_limit:*"))
        print(f"- Rate limit keys: {len(rate_limit_keys)}")
        
        # Show some rate limit keys as examples
        if rate_limit_keys:
            print("\nExample rate limit keys:")
            for key in rate_limit_keys[:5]:
                ttl = r.ttl(key)
                value = r.get(key)
                print(f"  - {key.decode()}: value={value.decode() if value else 'None'}, TTL={ttl}s")
                
    except Exception as e:
        print(f"✗ Error getting cache stats: {e}")

if __name__ == "__main__":
    print("Redis Cache Management Tool")
    print("=" * 50)
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "clear-all":
            print("\nClearing ALL cache entries...")
            clear_all_cache()
        elif command == "clear-rate-limits":
            print("\nClearing rate limit cache entries...")
            clear_rate_limit_cache()
        elif command == "stats":
            show_cache_stats()
        else:
            print(f"Unknown command: {command}")
            print("\nUsage:")
            print("  python clear_cache.py clear-all        # Clear all cache")
            print("  python clear_cache.py clear-rate-limits # Clear only rate limits")
            print("  python clear_cache.py stats            # Show cache statistics")
    else:
        # Default: show stats and clear rate limits
        show_cache_stats()
        print("\nDo you want to clear rate limit cache? (y/n): ", end="")
        if input().lower() == 'y':
            clear_rate_limit_cache()