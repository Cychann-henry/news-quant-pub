<template>
  <a-dropdown placement="bottom">
    <a class="ant-dropdown-link" @click.prevent>事件操作</a>
    <template #overlay>
      <a-menu>
        <a-menu-item v-for="e in events" :key="e.name" @click="add(e.name)">
          ➕ 加入「{{ e.name }}」
        </a-menu-item>
        <a-divider style="margin:4px 0" />
        <a-menu-item @click="createAndAdd">＋ 新建并加入</a-menu-item>
        <a-menu-item v-if="currentEvent" danger @click="remove">🗑 移出当前事件</a-menu-item>
      </a-menu>
    </template>
  </a-dropdown>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { message } from 'ant-design-vue'
import dayjs from 'dayjs'
import request from '@/request'

const props = defineProps({
  item: { type: Object, required: true },
  currentEvent: { type: String, default: '' }
})

const events = ref([])
const load = async () => { events.value = await request.get('/events') }

onMounted(load)

async function add (name) {
  await request.post('/event/news', {
    name,
    url: props.item.url,
    date: dayjs(props.item.date || props.item.pub_date).format('YYYY-MM-DD')
  })
  message.success(`已加入「${name}」`)
}

async function createAndAdd () {
  const name = prompt('事件名称?')?.trim()
  if (!name) return
  await request.post('/event', { name })
  await load()
  add(name)
}

async function remove () {
  if (!props.currentEvent) return
  await request.delete('/event/news', { data: { name: props.currentEvent, url: props.item.url } })
  message.success('已移出事件')
}
</script>