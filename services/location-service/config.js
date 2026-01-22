/**
 * Location Service - Centralized Configuration
 * Single source of truth for all service URLs and settings
 */

class ServiceConfig {
    constructor() {
        // Service Configuration
        this.SERVICE_NAME = 'location-service';
        this.SERVICE_VERSION = '2.0.0';
        this.PORT = parseInt(process.env.PORT || '8003');
        this.ENVIRONMENT = process.env.ENVIRONMENT || 'development';
        
        // Redis - SINGLE SOURCE
        this.REDIS_URL = process.env.REDIS_URL || 'redis://redis:6379/1';
        this.REDIS_MAX_CONNECTIONS = parseInt(process.env.REDIS_MAX_CONNECTIONS || '50');
        this.REDIS_SOCKET_TIMEOUT = parseInt(process.env.REDIS_SOCKET_TIMEOUT || '5000');
        
        // Geospatial Settings
        this.MAX_SEARCH_RADIUS_KM = parseFloat(process.env.MAX_SEARCH_RADIUS_KM || '10');
        this.LOCATION_UPDATE_INTERVAL = parseInt(process.env.LOCATION_UPDATE_INTERVAL || '5000'); // 5 seconds
        this.DRIVER_OFFLINE_THRESHOLD = parseInt(process.env.DRIVER_OFFLINE_THRESHOLD || '300000'); // 5 minutes
        
        // Performance
        this.WEBSOCKET_PING_INTERVAL = parseInt(process.env.WEBSOCKET_PING_INTERVAL || '30000'); // 30 seconds
        this.WEBSOCKET_PING_TIMEOUT = parseInt(process.env.WEBSOCKET_PING_TIMEOUT || '5000'); // 5 seconds
        
        // Caching
        this.CACHE_DRIVER_LOCATION_TTL = parseInt(process.env.CACHE_DRIVER_LOCATION_TTL || '300'); // 5 minutes
        this.CACHE_NEARBY_SEARCH_TTL = parseInt(process.env.CACHE_NEARBY_SEARCH_TTL || '60'); // 1 minute
        
        // Rate Limiting
        this.RATE_LIMIT_LOCATION_UPDATE = parseInt(process.env.RATE_LIMIT_LOCATION_UPDATE || '20'); // per minute
        
        // Validate required fields
        this.validate();
    }
    
    validate() {
        if (this.ENVIRONMENT === 'production') {
            const required = [
                'REDIS_URL'
            ];
            
            const missing = required.filter(field => !this[field]);
            
            if (missing.length > 0) {
                throw new Error(`Missing required configuration: ${missing.join(', ')}`);
            }
        }
        
        // Validate numeric ranges
        if (this.MAX_SEARCH_RADIUS_KM > 50) {
            throw new Error('MAX_SEARCH_RADIUS_KM cannot exceed 50km');
        }
        
        if (this.PORT < 1024 || this.PORT > 65535) {
            throw new Error('PORT must be between 1024 and 65535');
        }
    }
    
    isProduction() {
        return this.ENVIRONMENT === 'production';
    }
    
    isDevelopment() {
        return this.ENVIRONMENT === 'development';
    }
}

// Singleton instance
let configInstance = null;

function getConfig() {
    if (!configInstance) {
        configInstance = new ServiceConfig();
    }
    return configInstance;
}

function reloadConfig() {
    configInstance = new ServiceConfig();
    return configInstance;
}

module.exports = {
    getConfig,
    reloadConfig,
    ServiceConfig
};
