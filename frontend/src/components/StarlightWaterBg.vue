<template>
  <div class="starlight-stage" aria-hidden="true">
    <div class="aurora aurora-cyan"></div>
    <div class="aurora aurora-gold"></div>
    <div class="aurora aurora-indigo"></div>
    <div class="star-field"></div>

    <!-- 缓慢流动的双层丝绸水韵光波 -->
    <svg class="silk-waves" viewBox="0 0 1440 320" preserveAspectRatio="none">
      <defs>
        <linearGradient id="waveGrad1" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.06" />
          <stop offset="50%" stop-color="#e5c782" stop-opacity="0.16" />
          <stop offset="100%" stop-color="#38bdf8" stop-opacity="0.06" />
        </linearGradient>
        <linearGradient id="waveGrad2" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stop-color="#0ea5e9" stop-opacity="0.04" />
          <stop offset="50%" stop-color="#38bdf8" stop-opacity="0.18" />
          <stop offset="100%" stop-color="#0ea5e9" stop-opacity="0.04" />
        </linearGradient>
      </defs>
      <path
        class="wave wave-back"
        d="M0,192 C240,120 480,260 720,192 C960,124 1200,264 1440,180 L1440,320 L0,320 Z"
        fill="url(#waveGrad1)"
      />
      <path
        class="wave wave-front"
        d="M0,224 C220,280 460,148 720,220 C980,292 1220,152 1440,210 L1440,320 L0,320 Z"
        fill="url(#waveGrad2)"
      />
      <path
        class="wave-line"
        d="M0,224 C220,280 460,148 720,220 C980,292 1220,152 1440,210"
        fill="none"
        stroke="url(#waveGrad1)"
        stroke-width="1.5"
      />
    </svg>

    <div class="grain-overlay"></div>
  </div>
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted } from 'vue'

onMounted(() => {
  document.documentElement.classList.add('starlight-dark-bg')
  document.body.classList.add('starlight-dark-bg')
})

onBeforeUnmount(() => {
  document.documentElement.classList.remove('starlight-dark-bg')
  document.body.classList.remove('starlight-dark-bg')
})
</script>

<style scoped>
.starlight-stage {
  position: fixed;
  inset: 0;
  z-index: 0;
  overflow: hidden;
  pointer-events: none;
  background: radial-gradient(circle at 50% 0%, #0d2b57 0%, #06162e 52%, #030b18 100%);
}

.aurora {
  position: absolute;
  border-radius: 50%;
  filter: blur(72px);
  will-change: transform, opacity;
}

.aurora-cyan {
  width: 440px;
  height: 440px;
  top: -120px;
  left: -100px;
  background: radial-gradient(circle, rgba(14, 165, 233, 0.34) 0%, rgba(14, 165, 233, 0) 70%);
  animation: driftCyan 16s ease-in-out infinite alternate;
}

.aurora-gold {
  width: 360px;
  height: 360px;
  top: 18%;
  right: -110px;
  background: radial-gradient(circle, rgba(229, 199, 130, 0.22) 0%, rgba(212, 175, 55, 0) 70%);
  animation: driftGold 19s ease-in-out infinite alternate;
}

.aurora-indigo {
  width: 420px;
  height: 420px;
  bottom: 6%;
  left: 10%;
  background: radial-gradient(circle, rgba(37, 99, 235, 0.2) 0%, rgba(37, 99, 235, 0) 72%);
  animation: driftCyan 22s ease-in-out infinite alternate-reverse;
}

.star-field {
  position: absolute;
  inset: 0;
  background-image:
    radial-gradient(1.2px 1.2px at 14% 18%, rgba(255, 255, 255, 0.72), transparent),
    radial-gradient(1px 1px at 32% 8%, rgba(229, 199, 130, 0.8), transparent),
    radial-gradient(1.4px 1.4px at 78% 15%, rgba(186, 230, 253, 0.78), transparent),
    radial-gradient(1px 1px at 88% 36%, rgba(255, 255, 255, 0.55), transparent),
    radial-gradient(1.2px 1.2px at 22% 48%, rgba(229, 199, 130, 0.5), transparent),
    radial-gradient(1px 1px at 64% 62%, rgba(255, 255, 255, 0.45), transparent),
    radial-gradient(1.3px 1.3px at 45% 28%, rgba(125, 211, 252, 0.6), transparent),
    radial-gradient(1px 1px at 9% 74%, rgba(255, 255, 255, 0.45), transparent),
    radial-gradient(1.2px 1.2px at 92% 70%, rgba(229, 199, 130, 0.6), transparent);
  animation: twinkle 6s ease-in-out infinite alternate;
}

.silk-waves {
  position: absolute;
  bottom: 0;
  left: -10%;
  width: 120%;
  height: 220px;
}

.wave-back {
  animation: waveSlide 18s ease-in-out infinite alternate;
}

.wave-front,
.wave-line {
  animation: waveSlide 13s ease-in-out infinite alternate-reverse;
}

.grain-overlay {
  position: absolute;
  inset: 0;
  background-image: linear-gradient(180deg, rgba(255, 255, 255, 0.02) 0%, transparent 45%, rgba(3, 11, 24, 0.45) 100%);
}

@keyframes driftCyan {
  0% { transform: translate(0, 0) scale(1); }
  100% { transform: translate(60px, 44px) scale(1.16); }
}

@keyframes driftGold {
  0% { transform: translate(0, 0) scale(1); }
  100% { transform: translate(-54px, -36px) scale(1.18); }
}

@keyframes twinkle {
  0% { opacity: 0.55; }
  100% { opacity: 0.95; }
}

@keyframes waveSlide {
  0% { transform: translateX(-2%); }
  100% { transform: translateX(2%); }
}
</style>
