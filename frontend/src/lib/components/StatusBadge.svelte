<script lang="ts">
	import type { HardwareStatus, TicketPriority, TicketStatus } from '$lib/types';

	let {
		kind,
		value
	}: {
		kind: 'ticket' | 'priority' | 'hardware';
		value: TicketStatus | TicketPriority | HardwareStatus | string;
	} = $props();

	const styles: Record<string, { label: string; classes: string }> = {
		// Ticket status
		pendiente: { label: 'Pendiente', classes: 'bg-amber-100 text-amber-800 border-amber-200' },
		aprobado: { label: 'Aprobado', classes: 'bg-blue-100 text-blue-800 border-blue-200' },
		cumplido: { label: 'Cumplido', classes: 'bg-emerald-100 text-emerald-800 border-emerald-200' },
		// Priority
		baja: { label: 'Baja', classes: 'bg-slate-100 text-slate-700 border-slate-200' },
		media: { label: 'Media', classes: 'bg-sky-100 text-sky-800 border-sky-200' },
		alta: { label: 'Alta', classes: 'bg-rose-100 text-rose-800 border-rose-200' },
		// Hardware
		disponible: { label: 'Disponible', classes: 'bg-emerald-100 text-emerald-800 border-emerald-200' },
		prestado: { label: 'Prestado', classes: 'bg-amber-100 text-amber-800 border-amber-200' },
		mantenimiento: { label: 'Mantenimiento', classes: 'bg-orange-100 text-orange-800 border-orange-200' },
		baja_hw: { label: 'De baja', classes: 'bg-slate-200 text-slate-700 border-slate-300' }
	};

	const resolved = $derived.by(() => {
		if (kind === 'hardware' && value === 'baja') {
			return styles.baja_hw;
		}
		return styles[value] ?? { label: value, classes: 'bg-slate-100 text-slate-700 border-slate-200' };
	});
</script>

<span class={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${resolved.classes}`}>
	{resolved.label}
</span>
