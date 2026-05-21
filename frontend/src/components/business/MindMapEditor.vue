<template>
  <div ref="container" class="mind-wrap" />
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import MindElixir from 'mind-elixir'

const props = defineProps<{
  modelValue: string
  caseName: string
}>()

const emit = defineEmits<{ (e: 'update:modelValue', v: string): void }>()

const container = ref<HTMLDivElement | null>(null)
// eslint-disable-next-line @typescript-eslint/no-explicit-any
let mind: any = null

function buildData() {
  try {
    const o = JSON.parse(props.modelValue)
    if (o && o.nodeData) {
      return o
    }
  } catch {
    /* ignore */
  }
  return MindElixir.new(props.caseName || '用例')
}

onMounted(() => {
  if (!container.value) {
    return
  }
  mind = new MindElixir({
    el: container.value,
    direction: MindElixir.LEFT,
  })
  mind.init(buildData())
  mind.bus.addListener('operation', () => {
    emit('update:modelValue', JSON.stringify(mind.getData()))
  })
})

watch(
  () => [props.modelValue, props.caseName],
  () => {
    if (!mind) {
      return
    }
    try {
      mind.refresh(buildData())
    } catch {
      /* ignore */
    }
  },
)

onBeforeUnmount(() => {
  mind = null
})
</script>

<style scoped lang="scss">
.mind-wrap {
  width: 100%;
  height: 560px;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  overflow: hidden;
  background: #fafafa;
}
</style>
