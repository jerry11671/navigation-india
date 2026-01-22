/**
 * Performance Optimization Utilities for Admin Panel
 * React.memo, useMemo, useCallback wrappers
 */

import { memo, useMemo, useCallback } from 'react';

/**
 * Memoized component wrapper
 * Prevents unnecessary re-renders
 */
export const withMemo = (Component, propsAreEqual) => {
  return memo(Component, propsAreEqual);
};

/**
 * Custom hook for memoized expensive calculations
 */
export const useMemoizedValue = (factory, deps) => {
  return useMemo(factory, deps);
};

/**
 * Custom hook for memoized callbacks
 */
export const useMemoizedCallback = (callback, deps) => {
  return useCallback(callback, deps);
};

/**
 * Skeleton loader component for smooth loading states
 */
export const SkeletonLoader = ({ width = '100%', height = '20px', className = '' }) => (
  <div
    className={`skeleton-loader ${className}`}
    style={{
      width,
      height,
      background: 'linear-gradient(90deg, #1a1f3a 25%, #2a3555 50%, #1a1f3a 75%)',
      backgroundSize: '200% 100%',
      animation: 'skeleton-loading 1.5s ease-in-out infinite',
      borderRadius: '4px',
    }}
  />
);

/**
 * Smooth page transition wrapper
 */
export const PageTransition = ({ children }) => (
  <div
    style={{
      animation: 'fadeIn 0.3s ease-in-out',
    }}
  >
    {children}
  </div>
);
