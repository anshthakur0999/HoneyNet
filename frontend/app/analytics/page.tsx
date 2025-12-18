"use client"

import { useEffect, useState } from 'react'
import { Sidebar } from '@/components/layout/Sidebar'
import { Header } from '@/components/layout/Header'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { api } from '@/lib/api'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  LineChart,
  Line,
} from 'recharts'
import { Key, TrendingUp, Users, Shield } from 'lucide-react'

const COLORS = ['#8b5cf6', '#3b82f6', '#06b6d4', '#10b981', '#f97316', '#ef4444']

export default function AnalyticsPage() {
  const [attackTypes, setAttackTypes] = useState<{ type: string; count: number }[]>([])
  const [attacksOverTime, setAttacksOverTime] = useState<{ date: string; count: number }[]>([])
  const [credentials, setCredentials] = useState<{ username: string; password: string; count: number }[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [typesData, timeData, credsData] = await Promise.all([
          api.getAttackTypes(30),
          api.getAttacksOverTime(14),
          api.getCredentialsTried(20),
        ])
        
        setAttackTypes(typesData.data)
        setAttacksOverTime(timeData.data)
        setCredentials(credsData.data)
      } catch (error) {
        console.error('Failed to fetch analytics:', error)
      } finally {
        setLoading(false)
      }
    }

    fetchData()
  }, [])

  return (
    <div className="flex min-h-screen">
      <Sidebar />
      
      <main className="flex-1 ml-64">
        <Header 
          title="Analytics" 
          description="Attack patterns and behavioral insights"
        />
        
        <div className="p-6 space-y-6">
          {/* Attack Types Distribution */}
          <div className="grid gap-6 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Shield className="h-5 w-5 text-purple-400" />
                  Attack Types Distribution
                </CardTitle>
              </CardHeader>
              <CardContent>
                {loading ? (
                  <div className="h-[300px] bg-white/5 rounded animate-pulse" />
                ) : (
                  <ResponsiveContainer width="100%" height={300}>
                    <PieChart>
                      <Pie
                        data={attackTypes.slice(0, 6)}
                        cx="50%"
                        cy="50%"
                        innerRadius={60}
                        outerRadius={100}
                        paddingAngle={2}
                        dataKey="count"
                        nameKey="type"
                        label={({ type, percent }) => 
                          `${type.replace(/_/g, ' ')} (${(percent * 100).toFixed(0)}%)`
                        }
                        labelLine={false}
                      >
                        {attackTypes.slice(0, 6).map((_, index) => (
                          <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip
                        contentStyle={{
                          backgroundColor: 'rgba(0,0,0,0.9)',
                          border: '1px solid rgba(255,255,255,0.1)',
                          borderRadius: '8px',
                        }}
                      />
                    </PieChart>
                  </ResponsiveContainer>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <TrendingUp className="h-5 w-5 text-blue-400" />
                  Attacks Over Time (14 days)
                </CardTitle>
              </CardHeader>
              <CardContent>
                {loading ? (
                  <div className="h-[300px] bg-white/5 rounded animate-pulse" />
                ) : (
                  <ResponsiveContainer width="100%" height={300}>
                    <LineChart data={attacksOverTime}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                      <XAxis 
                        dataKey="date" 
                        stroke="#666"
                        fontSize={12}
                        tickFormatter={(value) => new Date(value).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}
                      />
                      <YAxis stroke="#666" fontSize={12} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: 'rgba(0,0,0,0.9)',
                          border: '1px solid rgba(255,255,255,0.1)',
                          borderRadius: '8px',
                        }}
                        labelFormatter={(value) => new Date(value).toLocaleDateString()}
                      />
                      <Line
                        type="monotone"
                        dataKey="count"
                        stroke="#8b5cf6"
                        strokeWidth={2}
                        dot={{ fill: '#8b5cf6', strokeWidth: 2 }}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                )}
              </CardContent>
            </Card>
          </div>

          {/* Top Credentials */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Key className="h-5 w-5 text-orange-400" />
                Most Commonly Tried Credentials
              </CardTitle>
            </CardHeader>
            <CardContent>
              {loading ? (
                <div className="space-y-3">
                  {[...Array(10)].map((_, i) => (
                    <div key={i} className="h-10 bg-white/5 rounded animate-pulse" />
                  ))}
                </div>
              ) : credentials.length === 0 ? (
                <p className="text-center text-gray-400 py-8">No credential data available</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead>
                      <tr className="border-b border-white/10">
                        <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">
                          Rank
                        </th>
                        <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">
                          Username
                        </th>
                        <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">
                          Password
                        </th>
                        <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">
                          Attempts
                        </th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-white/5">
                      {credentials.map((cred, index) => (
                        <tr key={index} className="hover:bg-white/5">
                          <td className="px-4 py-3">
                            <Badge variant={index < 3 ? 'danger' : 'secondary'}>
                              #{index + 1}
                            </Badge>
                          </td>
                          <td className="px-4 py-3 font-mono text-sm text-cyan-400">
                            {cred.username || '(empty)'}
                          </td>
                          <td className="px-4 py-3 font-mono text-sm text-orange-400">
                            {cred.password || '(empty)'}
                          </td>
                          <td className="px-4 py-3 text-sm text-white">
                            {cred.count.toLocaleString()}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Attack Types Bar Chart */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Users className="h-5 w-5 text-cyan-400" />
                Attack Types by Volume
              </CardTitle>
            </CardHeader>
            <CardContent>
              {loading ? (
                <div className="h-[300px] bg-white/5 rounded animate-pulse" />
              ) : (
                <ResponsiveContainer width="100%" height={300}>
                  <BarChart data={attackTypes.slice(0, 10)} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                    <XAxis type="number" stroke="#666" fontSize={12} />
                    <YAxis 
                      type="category" 
                      dataKey="type" 
                      stroke="#666" 
                      fontSize={12}
                      width={150}
                      tickFormatter={(value) => value.replace(/_/g, ' ')}
                    />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: 'rgba(0,0,0,0.9)',
                        border: '1px solid rgba(255,255,255,0.1)',
                        borderRadius: '8px',
                      }}
                    />
                    <Bar dataKey="count" fill="#8b5cf6" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              )}
            </CardContent>
          </Card>
        </div>
      </main>
    </div>
  )
}

