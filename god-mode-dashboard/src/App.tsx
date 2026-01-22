import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import { Activity, Zap, TrendingUp, Users, DollarSign, AlertTriangle, Clock, Target, Brain } from 'lucide-react'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'

interface MetricTile {
  id: string
  title: string
  value: string
  change: string
  icon: any
  color: string
  status: 'healthy' | 'warning' | 'critical'
}

function App() {
  const [tiles, setTiles] = useState<MetricTile[]>([
    { id: '1', title: 'Active Rides', value: '0', change: '+0%', icon: Activity, color: 'from-blue-500 to-cyan-500', status: 'healthy' },
    { id: '2', title: 'Revenue (24h)', value: '₹0', change: '+0%', icon: DollarSign, color: 'from-green-500 to-emerald-500', status: 'healthy' },
    { id: '3', title: 'System Health', value: '100%', change: 'All Green', icon: Zap, color: 'from-purple-500 to-pink-500', status: 'healthy' },
    { id: '4', title: 'Active Drivers', value: '0', change: '+0%', icon: Users, color: 'from-orange-500 to-red-500', status: 'healthy' },
    { id: '5', title: 'Avg Response', value: '12ms', change: '-5ms', icon: Clock, color: 'from-teal-500 to-blue-500', status: 'healthy' },
    { id: '6', title: 'Conversion', value: '0%', change: '+0%', icon: Target, color: 'from-indigo-500 to-purple-500', status: 'healthy' },
    { id: '7', title: 'Alerts', value: '0', change: 'None', icon: AlertTriangle, color: 'from-yellow-500 to-orange-500', status: 'healthy' },
    { id: '8', title: 'AI Decisions', value: '0', change: '+0', icon: Brain, color: 'from-pink-500 to-rose-500', status: 'healthy' },
    { id: '9', title: 'Growth Rate', value: '+0%', change: 'Stable', icon: TrendingUp, color: 'from-cyan-500 to-blue-500', status: 'healthy' },
  ])

  const [gatewayHealth, setGatewayHealth] = useState<any>(null)

  useEffect(() => {
    const fetchHealth = async () => {
      try {
        const response = await fetch('http://localhost:8080/health')
        const data = await response.json()
        setGatewayHealth(data)
        
        // Update system health tile
        const allHealthy = data.status === 'healthy' && 
          Object.values(data.checks?.upstreams || {}).every((u: any) => u.status === 'healthy')
        
        setTiles(prev => prev.map(tile => 
          tile.id === '3' ? {
            ...tile,
            value: allHealthy ? '100%' : data.status === 'degraded' ? '85%' : '50%',
            status: allHealthy ? 'healthy' : data.status === 'degraded' ? 'warning' : 'critical'
          } : tile
        ))
      } catch (error) {
        console.error('Failed to fetch gateway health:', error)
      }
    }

    fetchHealth()
    const interval = setInterval(fetchHealth, 5000)
    return () => clearInterval(interval)
  }, [])

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'healthy': return 'border-green-500/50'
      case 'warning': return 'border-yellow-500/50'
      case 'critical': return 'border-red-500/50'
      default: return 'border-gray-500/50'
    }
  }

  const getPulseColor = (status: string) => {
    switch (status) {
      case 'healthy': return 'bg-green-500'
      case 'warning': return 'bg-yellow-500'
      case 'critical': return 'bg-red-500'
      default: return 'bg-gray-500'
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-black to-gray-900 text-white p-6">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <motion.div 
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          <h1 className="text-4xl font-bold bg-gradient-to-r from-cyan-400 via-purple-400 to-pink-400 bg-clip-text text-transparent">
            Ω OMEGA DASHBOARD
          </h1>
          <p className="text-gray-400 mt-2">God Mode - Real-time System Oversight</p>
        </motion.div>

        {/* 3x3 Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {tiles.map((tile, index) => {
            const Icon = tile.icon
            return (
              <motion.div
                key={tile.id}
                initial={{ opacity: 0, scale: 0.9 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: index * 0.05 }}
                className={`relative bg-gray-800/50 backdrop-blur-sm border ${getStatusColor(tile.status)} rounded-xl p-6 hover:scale-105 transition-transform duration-200`}
              >
                {/* Pulse indicator */}
                <div className="absolute top-4 right-4">
                  <div className={`w-3 h-3 ${getPulseColor(tile.status)} rounded-full animate-pulse`}></div>
                </div>

                {/* Icon */}
                <div className={`w-12 h-12 rounded-lg bg-gradient-to-br ${tile.color} flex items-center justify-center mb-4`}>
                  <Icon className="w-6 h-6 text-white" />
                </div>

                {/* Content */}
                <h3 className="text-gray-400 text-sm font-medium mb-2">{tile.title}</h3>
                <div className="flex items-baseline gap-2">
                  <span className="text-3xl font-bold">{tile.value}</span>
                  <span className={`text-sm ${tile.change.startsWith('+') ? 'text-green-400' : tile.change.startsWith('-') ? 'text-red-400' : 'text-gray-400'}`}>
                    {tile.change}
                  </span>
                </div>
              </motion.div>
            )
          })}
        </div>

        {/* Gateway Health Detail */}
        {gatewayHealth && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.5 }}
            className="mt-8 bg-gray-800/50 backdrop-blur-sm border border-gray-700 rounded-xl p-6"
          >
            <h2 className="text-xl font-bold mb-4 flex items-center gap-2">
              <Zap className="w-5 h-5 text-cyan-400" />
              Gateway Upstreams
            </h2>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              {Object.entries(gatewayHealth.checks?.upstreams || {}).map(([name, data]: [string, any]) => (
                <div key={name} className="bg-gray-900/50 rounded-lg p-3">
                  <div className="flex items-center gap-2 mb-1">
                    <div className={`w-2 h-2 rounded-full ${data.status === 'healthy' ? 'bg-green-500' : 'bg-red-500'}`}></div>
                    <span className="text-sm font-medium text-gray-300">{name}</span>
                  </div>
                  <span className="text-xs text-gray-500">{data.latency_ms}ms</span>
                </div>
              ))}
            </div>
          </motion.div>
        )}
      </div>
    </div>
  )
}

export default App
