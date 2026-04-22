
const btn = document.getElementById('analyze-btn')
const input = document.getElementById('stock-input')
const loading = document.getElementById('loading')
const dashboard = document.getElementById('dashboard')
const dropdown = document.getElementById('stock-dropdown')

let allStocks = []
let currentFiltered = []
let selectedIndex = -1

// Fetch all stocks on load
document.addEventListener('DOMContentLoaded', async () => {
    try {
        const response = await fetch('/api/stocks')
        if (response.ok) {
            const data = await response.json()
            allStocks = data.stocks
            console.log(`Loaded ${allStocks.length} stocks`)
        }
    } catch (error) {
        console.error('Failed to load stocks:', error)
    }
})

// Input event for autocomplete
input.addEventListener('input', (e) => {
    const value = e.target.value.trim().toUpperCase()
    selectedIndex = -1 // Reset selection on input

    if (!value) {
        dropdown.classList.add('hidden')
        currentFiltered = []
        return
    }

    currentFiltered = allStocks.filter(stock =>
        stock.ts_code.includes(value) ||
        stock.name.includes(value)
    ).slice(0, 10) // Limit to 10 results

    renderDropdown(currentFiltered)
})

// Keyboard navigation
input.addEventListener('keydown', (e) => {
    if (dropdown.classList.contains('hidden') && e.key !== 'Enter') return

    if (e.key === 'ArrowDown') {
        e.preventDefault()
        selectedIndex++
        if (selectedIndex >= currentFiltered.length) selectedIndex = 0
        renderDropdown(currentFiltered, selectedIndex)
    } else if (e.key === 'ArrowUp') {
        e.preventDefault()
        selectedIndex--
        if (selectedIndex < 0) selectedIndex = currentFiltered.length - 1
        renderDropdown(currentFiltered, selectedIndex)
    } else if (e.key === 'Enter') {
        e.preventDefault()
        if (selectedIndex >= 0 && selectedIndex < currentFiltered.length) {
            const stock = currentFiltered[selectedIndex]
            selectStock(stock.ts_code, stock.name)
        } else {
            // Smart match or direct submit
            handleSmartSubmit()
        }
    }
})

// Focus event to show dropdown if there is value
input.addEventListener('focus', () => {
    if (input.value.trim() && dropdown.children.length > 0) {
        dropdown.classList.remove('hidden')
    }
})

// Click outside to close dropdown
document.addEventListener('click', (e) => {
    if (!input.contains(e.target) && !dropdown.contains(e.target)) {
        dropdown.classList.add('hidden')
    }
})

function renderDropdown(stocks, highlightIndex = -1) {
    if (stocks.length === 0) {
        dropdown.classList.add('hidden')
        return
    }

    dropdown.innerHTML = stocks.map((stock, index) => {
        const isHighlighted = index === highlightIndex
        const bgClass = isHighlighted ? 'bg-blue-100' : 'hover:bg-gray-100'
        return `
        <div class="px-4 py-2 ${bgClass} cursor-pointer flex justify-between items-center" 
             onclick="selectStock('${stock.ts_code}', '${stock.name}')">
            <span class="font-medium text-gray-900">${stock.ts_code}</span>
            <span class="text-gray-600">${stock.name}</span>
        </div>
    `}).join('')

    dropdown.classList.remove('hidden')
}

function selectStock(code, name) {
    input.value = code
    dropdown.classList.add('hidden')
    triggerAnalyze(code, name)
}

function handleSmartSubmit() {
    const value = input.value.trim().toUpperCase()
    if (!value) return

    // Try to find an exact match or best match in allStocks
    // Priority: Exact TS Code > Exact Name > TS Code starts with > Name starts with
    let match = allStocks.find(s => s.ts_code === value) ||
        allStocks.find(s => s.name === value) ||
        allStocks.find(s => s.ts_code.startsWith(value)) ||
        allStocks.find(s => s.name.startsWith(value))

    if (match) {
        // Update input to show the full code if we found a match
        input.value = match.ts_code
        selectStock(match.ts_code, match.name)
    } else {
        // Fallback to raw input if no match found (might fail 422 if invalid, but user insisted)
        triggerAnalyze(value)
    }
}

btn.addEventListener('click', () => {
    handleSmartSubmit()
})

async function triggerAnalyze(code, name = null) {
    // UI State: Loading
    btn.disabled = true
    btn.innerText = '分析中...'
    loading.classList.remove('hidden')
    dashboard.classList.add('hidden')
    dropdown.classList.add('hidden')

    // Clear previous results
    document.getElementById('report-fundamental').innerHTML = ''
    document.getElementById('report-technical').innerHTML = ''
    document.getElementById('report-funds').innerHTML = ''
    document.getElementById('report-news').innerHTML = ''
    document.getElementById('report-conclusion').innerHTML = ''

    // Buffers for streaming content
    const buffers = {
        fundamental: '',
        technical: '',
        funds: '',
        news: '',
        conclusion: ''
    }

    let conclusionStarted = false

    try {
        const response = await fetch('/api/analyze', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                stock_code: code,
                stock_name: name
            })
        })

        if (!response.ok) {
            throw new Error('API request failed')
        }

        // Show dashboard immediately
        dashboard.classList.remove('hidden')
        loading.classList.add('hidden')

        const reader = response.body.getReader()
        const decoder = new TextDecoder()
        let buffer = ''

        while (true) {
            const { done, value } = await reader.read()
            if (done) break

            buffer += decoder.decode(value, { stream: true })
            const lines = buffer.split('\n')
            buffer = lines.pop() // Keep incomplete line in buffer

            for (const line of lines) {
                if (!line.trim()) continue

                try {
                    const event = JSON.parse(line)

                    if (event.type === 'meta') {
                        // Update header
                        document.getElementById('stock-name').innerText = event.data.name || event.data.code
                        document.getElementById('stock-code').innerText = event.data.code
                        document.getElementById('stock-price').innerText = event.data.price.toFixed(2)
                    } else if (event.type === 'error') {
                        console.error('Stream error:', event.message)
                        // Optionally show error in UI
                    } else if (event.type === 'done') {
                        console.log('Analysis complete')
                    } else if (buffers.hasOwnProperty(event.type)) {
                        // Append content and update UI
                        buffers[event.type] += event.content
                        const elementId = event.type === 'conclusion' ? 'report-conclusion' : `report-${event.type}`
                        const element = document.getElementById(elementId)
                        element.innerHTML = marked.parse(buffers[event.type])

                        if (event.type === 'conclusion') {
                            // Auto-scroll the entire page to the bottom for the conclusion
                            window.scrollTo({
                                top: document.body.scrollHeight,
                                behavior: 'smooth'
                            })
                        } else {
                            scrollToBottom(element)
                        }
                    }
                } catch (e) {
                    console.error('Error parsing JSON line:', e, line)
                }
            }
        }

    } catch (error) {
        alert('分析失败: ' + error.message)
        loading.classList.add('hidden')
    } finally {
        // UI State: Reset
        btn.disabled = false
        btn.innerText = '分析'
    }
}

// renderDashboard function is no longer needed as we update in real-time
// keeping it empty or removing it would be fine, but let's just remove calls to it.

function scrollToBottom(element) {
    if (element) {
        element.scrollTop = element.scrollHeight
    }
}
