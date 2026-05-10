import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useMapStore = defineStore('map', () => {
  // ======================= 统计数据相关状态 =======================

  /**
   * 分布统计数据
   */
  const distributionStats = ref([])

  /**
   * 当前统计维度
   */
  const statsDimension = ref('continent')

  /**
   * 全球统计概览
   */
  const globalStats = ref({
    totalNodes: 0,
    activeNodes: 0,
    globalActiveRate: 0,
    activeContinents: 0,
    activeCountries: 0,
    totalContinents: 0,
    totalCountries: 0
  })

  // ======================= Actions =======================

  /**
   * 更新分布统计数据
   */
  const updateDistributionStats = (stats) => {
    distributionStats.value = stats
  }

  /**
   * 切换统计维度
   */
  const switchStatsDimension = (dimension) => {
    statsDimension.value = dimension
  }

  /**
   * 更新全球统计
   */
  const updateGlobalStats = (stats) => {
    globalStats.value = stats
  }

  return {
    // State
    distributionStats,
    statsDimension,
    globalStats,

    // Actions
    updateDistributionStats,
    switchStatsDimension,
    updateGlobalStats
  }
})
