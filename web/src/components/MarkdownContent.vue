<script setup lang="ts">
import { computed } from "vue";
import MarkdownIt from "markdown-it";
import DOMPurify from "dompurify";

const props = defineProps<{ content: string }>();
const parser = new MarkdownIt({ html: false, linkify: false });
const html = computed(() => DOMPurify.sanitize(parser.render(props.content)));
</script>
<template><div class="markdown-content" v-html="html" /></template>
