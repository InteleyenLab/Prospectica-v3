<template>
  <div class="live-progress-card">
    <div class="live-progress-header">
      <div class="live-progress-title">
        <span v-if="active" class="live-dot" aria-hidden="true"></span>
        <span>{{ label }}</span>
      </div>
      <div class="live-progress-meta">
        <span v-if="active" class="live-elapsed mono">{{ elapsedFormatted }}</span>
        <span v-if="!indeterminate" class="live-pct mono">{{ displayProgress }}%</span>
        <span v-else class="live-pct mono">En curso</span>
      </div>
    </div>

    <div class="live-progress-track" :class="{ indeterminate }">
      <div
        v-if="!indeterminate"
        class="live-progress-fill"
        :class="{ active }"
        :style="{ width: `${Math.max(2, Math.min(100, displayProgress))}%` }"
      ></div>
      <div v-else class="live-progress-indeterminate"></div>
    </div>

    <div v-if="detail" class="live-progress-detail">{{ detail }}</div>
  </div>
</template>

<script setup>
import { ref, watch, computed, onMounted, onUnmounted } from 'vue'

const props = defineProps({
  progress: { type: Number, default: 0 },
  label: { type: String, default: 'Procesando...' },
  detail: { type: String, default: '' },
  active: { type: Boolean, default: true },
  indeterminate: { type: Boolean, default: false }
})

const clampPct = (val) => Math.max(0, Math.min(100, Math.round(Number(val) || 0)))

const displayProgress = ref(clampPct(props.progress))
const elapsedSeconds = ref(0)
let animTimer = null
let clockTimer = null

const stepTowardsTarget = () => {
  const target = clampPct(props.progress)
  if (displayProgress.value === target) {
    if (animTimer) {
      clearInterval(animTimer)
      animTimer = null
    }
    return
  }
  const delta = target - displayProgress.value
  // Sube o ajusta continuamente 1% por tick hasta alcanzar el % real (nunca inventa ni supera el valor del backend)
  displayProgress.value += delta > 0 ? 1 : -1
}

watch(
  () => props.progress,
  () => {
    const target = clampPct(props.progress)
    if (target < displayProgress.value) {
      displayProgress.value = target
    }
    if (!animTimer && displayProgress.value !== target) {
      animTimer = setInterval(stepTowardsTarget, 35)
    }
  },
  { immediate: true }
)

watch(
  () => props.active,
  (isActive) => {
    if (isActive && !clockTimer) {
      clockTimer = setInterval(() => {
        elapsedSeconds.value += 1
      }, 1000)
    } else if (!isActive && clockTimer) {
      clearInterval(clockTimer)
      clockTimer = null
    }
  },
  { immediate: true }
)

const elapsedFormatted = computed(() => {
  const mins = Math.floor(elapsedSeconds.value / 60)
  const secs = elapsedSeconds.value % 60
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`
})

onMounted(() => {
  if (props.active && !clockTimer) {
    clockTimer = setInterval(() => {
      elapsedSeconds.value += 1
    }, 1000)
  }
})

onUnmounted(() => {
  if (animTimer) clearInterval(animTimer)
  if (clockTimer) clearInterval(clockTimer)
})
</script>

<style scoped>
.live-progress-card {
  background: #F8FAFC;
  border: 1px solid #CBD5E1;
  border-radius: 8px;
  padding: 10px 14px;
  margin: 8px 0;
}

.live-progress-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.live-progress-title {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 12.5px;
  font-weight: 600;
  color: #0F172A;
}

.live-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #0F766E;
  animation: livePulse 1.4s infinite ease-in-out;
}

@keyframes livePulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.45; transform: scale(0.85); }
}

.live-progress-meta {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
}

.live-elapsed {
  color: #64748B;
}

.live-pct {
  font-weight: 700;
  color: #0F766E;
  min-width: 38px;
  text-align: right;
}

.live-progress-track {
  position: relative;
  width: 100%;
  height: 8px;
  background: #E2E8F0;
  border-radius: 999px;
  overflow: hidden;
}

.live-progress-fill {
  height: 100%;
  background: linear-gradient(90deg, #0F766E, #14B8A6);
  border-radius: 999px;
  transition: width 0.08s linear;
  position: relative;
}

.live-progress-fill.active::after {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.35), transparent);
  animation: progressShimmer 1.6s infinite linear;
}

@keyframes progressShimmer {
  0% { transform: translateX(-100%); }
  100% { transform: translateX(100%); }
}

.live-progress-indeterminate {
  width: 38%;
  height: 100%;
  background: linear-gradient(90deg, #0F766E, #14B8A6);
  border-radius: 999px;
  animation: indeterminateSlide 1.4s infinite ease-in-out;
}

@keyframes indeterminateSlide {
  0% { transform: translateX(-100%); }
  100% { transform: translateX(300%); }
}

.live-progress-detail {
  margin-top: 6px;
  font-size: 11.5px;
  color: #475569;
  line-height: 1.4;
}

.mono {
  font-family: 'JetBrains Mono', monospace;
}
</style>
