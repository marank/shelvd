<script setup lang="ts">
import { useQuery } from '@tanstack/vue-query'
import { Puzzle } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { packageProblem } from '@/addons/loader'
import { api } from '@/api/client'
import { unwrap } from '@/api/errors'
import { Badge } from '@/components/ui/badge'

/** Admins: the add-on packages mounted on this server, and why one is left out. Nothing is
 * shown on a server without any. */
const { t } = useI18n()
const packages = useQuery({
  queryKey: ['addon-packages'],
  queryFn: () => unwrap(api.GET('/api/addons')),
})
const rows = computed(() =>
  (packages.data.value ?? []).map((addon) => ({ ...addon, problem: packageProblem(addon) })),
)
</script>

<template>
  <section v-if="rows.length" class="grid gap-2" data-testid="addon-packages">
    <h2
      class="flex items-center gap-1.5 font-mono text-[11px] tracking-wider text-muted-foreground uppercase"
    >
      <Puzzle class="size-3.5" />
      {{ t('integrations.addons.title') }}
    </h2>
    <article
      v-for="(addon, index) in rows"
      :key="`${addon.name}-${index}`"
      class="grid gap-1 rounded-lg border bg-card p-4"
      :data-testid="`addon-${addon.name}`"
    >
      <div class="flex flex-wrap items-center gap-2">
        <h3 class="font-medium">{{ addon.name }}</h3>
        <span v-if="addon.version" class="tabular font-mono text-xs text-muted-foreground">
          {{ addon.version }}
        </span>
        <Badge :variant="addon.problem ? 'outline' : 'secondary'" class="font-mono text-[11px]">
          <span
            class="size-1.5 rounded-full"
            :class="addon.problem ? 'bg-warning' : 'bg-success'"
          />
          {{ t(`integrations.addons.${addon.problem ? 'leftOut' : 'active'}`) }}
        </Badge>
      </div>
      <p v-if="addon.problem" class="text-sm text-muted-foreground">
        {{ t(`integrations.addons.reasons.${addon.problem}`, { requires: addon.requires }) }}
      </p>
    </article>
  </section>
</template>
