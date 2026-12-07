<script lang="ts">
	import { onMount } from 'svelte';
	import { apiFetch, ApiError } from '$lib/api';
	import { auth } from '$lib/stores/auth.svelte';
	import type { Ticket, TicketCategory, TicketPriority } from '$lib/types';
	import { CheckCircle2, Copy, Lock, Send, Sparkles } from 'lucide-svelte';

	let categories = $state<TicketCategory[]>([]);
	let loadingCats = $state(true);
	let selectedCategoryId = $state<number | null>(null);
	let title = $state('');
	let description = $state('');
	let priority = $state<TicketPriority>('media');
	let requesterName = $state('');
	let requesterEmail = $state('');
	let requesterDepartment = $state('');

	let submitting = $state(false);
	let errorMsg = $state('');
	let createdTicket = $state<Ticket | null>(null);
	let copied = $state(false);

	const selectedCategory = $derived(categories.find((c) => c.id === selectedCategoryId) ?? null);
	const needsLoginForCategory = $derived(
		Boolean(selectedCategory?.requires_profile && !auth.isAuthenticated)
	);

	onMount(async () => {
		try {
			categories = await apiFetch<TicketCategory[]>('/api/categories');
			const firstPublic = categories.find((c) => !c.requires_profile) ?? categories[0];
			if (firstPublic) selectedCategoryId = firstPublic.id;
		} catch (e) {
			errorMsg = e instanceof Error ? e.message : 'No se pudieron cargar las categorías.';
		} finally {
			loadingCats = false;
		}
	});

	async function handleSubmit(event: SubmitEvent) {
		event.preventDefault();
		if (!selectedCategoryId || needsLoginForCategory) return;

		errorMsg = '';
		submitting = true;
		try {
			const payload: Record<string, unknown> = {
				category_id: selectedCategoryId,
				title,
				description,
				priority
			};
			if (!auth.isAuthenticated) {
				payload.requester_name = requesterName;
				payload.requester_email = requesterEmail;
				payload.requester_department = requesterDepartment;
			}
			createdTicket = await apiFetch<Ticket>('/api/tickets', {
				method: 'POST',
				body: JSON.stringify(payload)
			});
			title = '';
			description = '';
			priority = 'media';
		} catch (e) {
			errorMsg = e instanceof ApiError ? e.message : 'Error al enviar el ticket.';
		} finally {
			submitting = false;
		}
	}

	async function copyCode() {
		if (!createdTicket) return;
		await navigator.clipboard.writeText(createdTicket.tracking_code);
		copied = true;
		setTimeout(() => (copied = false), 2000);
	}
</script>

<div class="mx-auto max-w-3xl space-y-6">
	<div class="space-y-2">
		<h1 class="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
			Levantar un Ticket de Soporte
		</h1>
		<p class="text-sm text-slate-600">
			Para solicitudes simples como mouse, auriculares o consultas generales no necesitás iniciar sesión.
			Para accesos, licencias o equipamiento principal, ingresá con tu perfil.
		</p>
	</div>

	{#if createdTicket}
		<div class="rounded-2xl border border-emerald-200 bg-emerald-50 p-6 shadow-xs">
			<div class="flex items-start gap-3">
				<CheckCircle2 class="mt-0.5 h-6 w-6 shrink-0 text-emerald-600" />
				<div class="flex-1 space-y-3">
					<div>
						<h2 class="text-lg font-semibold text-emerald-950">¡Ticket creado correctamente!</h2>
						<p class="text-sm text-emerald-800">
							Guardá este código de seguimiento para consultar el avance cuando quieras:
						</p>
					</div>
					<div class="flex flex-wrap items-center gap-3">
						<code class="rounded-xl border border-emerald-300 bg-white px-4 py-2 text-xl font-bold tracking-wider text-emerald-900">
							{createdTicket.tracking_code}
						</code>
						<button
							type="button"
							onclick={copyCode}
							class="inline-flex items-center gap-1.5 rounded-lg border border-emerald-300 bg-white px-3 py-2 text-sm font-medium text-emerald-800 hover:bg-emerald-100"
						>
							<Copy class="h-4 w-4" />
							{copied ? 'Copiado' : 'Copiar código'}
						</button>
						<a
							href={`/seguir?code=${createdTicket.tracking_code}`}
							class="inline-flex items-center gap-1.5 rounded-lg bg-emerald-700 px-3.5 py-2 text-sm font-medium text-white hover:bg-emerald-800"
						>
							Ver seguimiento
						</a>
					</div>
					<button
						type="button"
						onclick={() => (createdTicket = null)}
						class="text-sm font-medium text-emerald-800 underline hover:text-emerald-950"
					>
						Crear otro ticket
					</button>
				</div>
			</div>
		</div>
	{/if}

	<form
		onsubmit={handleSubmit}
		class="space-y-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs sm:p-8"
	>
		{#if errorMsg}
			<div class="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
				{errorMsg}
			</div>
		{/if}

		<div class="space-y-3">
			<span class="block text-sm font-semibold text-slate-800">1. Elegí el tipo de solicitud</span>
			{#if loadingCats}
				<p class="text-sm text-slate-500">Cargando categorías...</p>
			{:else}
				<div class="grid gap-3 sm:grid-cols-2">
					{#each categories as cat}
						{@const locked = cat.requires_profile && !auth.isAuthenticated}
						{@const selected = selectedCategoryId === cat.id}
						<button
							type="button"
							onclick={() => (selectedCategoryId = cat.id)}
							class={`flex flex-col items-start gap-1 rounded-xl border p-3.5 text-left transition ${
								selected
									? 'border-indigo-600 bg-indigo-50/70 ring-2 ring-indigo-600/20'
									: 'border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50'
							}`}
						>
							<div class="flex w-full items-center justify-between gap-2">
								<span class="text-sm font-semibold text-slate-900">{cat.name}</span>
								{#if cat.requires_profile}
									<span
										class={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-medium ${
											locked
												? 'bg-amber-100 text-amber-800'
												: 'bg-indigo-100 text-indigo-800'
										}`}
									>
										<Lock class="h-3 w-3" />
										Requiere perfil
									</span>
								{:else}
									<span class="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2 py-0.5 text-[11px] font-medium text-emerald-800">
										<Sparkles class="h-3 w-3" />
										Sin perfil
									</span>
								{/if}
							</div>
							<p class="text-xs text-slate-600">{cat.description}</p>
						</button>
					{/each}
				</div>
			{/if}
		</div>

		{#if needsLoginForCategory}
			<div class="flex flex-col items-start justify-between gap-3 rounded-xl border border-amber-200 bg-amber-50 p-4 sm:flex-row sm:items-center">
				<div class="text-sm text-amber-900">
					<strong>Esta categoría requiere perfil.</strong> Iniciá sesión con tu cuenta para solicitar
					accesos, licencias o equipamiento principal.
				</div>
				<a
					href="/login"
					class="shrink-0 rounded-lg bg-amber-600 px-4 py-2 text-sm font-medium text-white hover:bg-amber-700"
				>
					Iniciar sesión
				</a>
			</div>
		{/if}

		{#if !auth.isAuthenticated}
			<div class="space-y-4 border-t border-slate-100 pt-5">
				<span class="block text-sm font-semibold text-slate-800">2. Tus datos (sin necesidad de perfil)</span>
				<div class="grid gap-4 sm:grid-cols-3">
					<div>
						<label for="req-name" class="mb-1 block text-xs font-medium text-slate-700">
							Nombre y apellido *
						</label>
						<input
							id="req-name"
							type="text"
							required
							bind:value={requesterName}
							placeholder="Ej. Ana García"
							class="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
						/>
					</div>
					<div>
						<label for="req-email" class="mb-1 block text-xs font-medium text-slate-700">
							Email interno *
						</label>
						<input
							id="req-email"
							type="email"
							required
							bind:value={requesterEmail}
							placeholder="agarcia@empresa.local"
							class="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
						/>
					</div>
					<div>
						<label for="req-dept" class="mb-1 block text-xs font-medium text-slate-700">
							Sector / Área *
						</label>
						<input
							id="req-dept"
							type="text"
							required
							bind:value={requesterDepartment}
							placeholder="Ej. Administración"
							class="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
						/>
					</div>
				</div>
			</div>
		{:else if auth.user}
			<div class="rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-700">
				Solicitante autenticado: <strong>{auth.user.full_name}</strong> ({auth.user.department} · {auth.user.email})
			</div>
		{/if}

		<div class="space-y-4 border-t border-slate-100 pt-5">
			<span class="block text-sm font-semibold text-slate-800">
				{auth.isAuthenticated ? '2.' : '3.'} Detalle del pedido
			</span>
			<div class="grid gap-4 sm:grid-cols-3">
				<div class="sm:col-span-2">
					<label for="ticket-title" class="mb-1 block text-xs font-medium text-slate-700">
						Asunto *
					</label>
					<input
						id="ticket-title"
						type="text"
						required
						minlength="3"
						bind:value={title}
						placeholder="Ej. Necesito un mouse nuevo / Auriculares"
						class="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
					/>
				</div>
				<div>
					<label for="ticket-priority" class="mb-1 block text-xs font-medium text-slate-700">
						Prioridad
					</label>
					<select
						id="ticket-priority"
						bind:value={priority}
						class="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
					>
						<option value="baja">Baja</option>
						<option value="media">Media</option>
						<option value="alta">Alta</option>
					</select>
				</div>
			</div>

			<div>
				<label for="ticket-desc" class="mb-1 block text-xs font-medium text-slate-700">
					Descripción *
				</label>
				<textarea
					id="ticket-desc"
					rows="4"
					required
					minlength="5"
					bind:value={description}
					placeholder="Contanos qué necesitás, si es reemplazo o préstamo temporal, y tu ubicación o interno..."
					class="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
				></textarea>
			</div>
		</div>

		<div class="flex justify-end">
			<button
				type="submit"
				disabled={submitting || needsLoginForCategory || !selectedCategoryId}
				class="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white shadow-xs transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
			>
				<Send class="h-4 w-4" />
				{submitting ? 'Enviando...' : 'Enviar Ticket'}
			</button>
		</div>
	</form>
</div>
