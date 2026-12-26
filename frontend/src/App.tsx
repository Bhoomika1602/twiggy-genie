import { useState, useRef, useEffect } from 'react'
import AuthScreen from './components/AuthScreen'
import type { PointerEvent as ReactPointerEvent } from 'react'
import ReactMarkdown from 'react-markdown'
import ProfilePanel from './components/ProfilePanel'


import remarkGfm from 'remark-gfm'
import {
  Plus,
  MessageSquare,
  ShoppingBag,
  Send,
  Sparkles,
  MapPin,
  Minus,
  Trash2,
  Bot,
  ChevronRight,
  LoaderCircle,
} from 'lucide-react'

const restaurants = [
  { id: 'R001', name: 'Chaat Hub 1', cuisine: 'North Indian · Street Food', rating: '4.7', time: '35–45 min', price: '₹200–400', emoji: '🥘' },
  { id: 'R031', name: 'Biryani Express 31', cuisine: 'Biryani · Indian', rating: '4.7', time: '30–40 min', price: '₹300–500', emoji: '🍛' },
  { id: 'R073', name: 'Tadka Cafe 73', cuisine: 'Cafe · Indian', rating: '4.6', time: '25–35 min', price: '₹150–300', emoji: '🍲' },
]

type CartItem = {
  id: string
  dish_id: string
  name: string
  price: number
  quantity: number
}

function App() {
  const [message, setMessage] = useState('')
  const [token, setToken] = useState<string | null>(
    () => sessionStorage.getItem('twiggy_token')
  )
  const [pendingConfirmationId, setPendingConfirmationId] = useState<string | null>(null)
  const [pendingHighValueConfirmation, setPendingHighValueConfirmation] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [activityText, setActivityText] = useState('Twiggy Genie is thinking...')
  const [toolActivities, setToolActivities] = useState<
    { tool: string; label: string; status: 'running' | 'done' }[]
  >([])
  const [cart, setCart] = useState<CartItem[]>([])
  const [profileOpen, setProfileOpen] = useState(false)
  const [messages, setMessages] = useState([
    { role: 'assistant', text: 'Hey there! 👋 I’m Twiggy Genie, your AI food-ordering assistant. Tell me what you’re craving, and I’ll find something delicious for you!' },
  ])

  const subtotal = cart.reduce((sum, item) => sum + item.price * item.quantity, 0)
  const totalItems = cart.reduce((sum, item) => sum + item.quantity, 0)
  const [leftWidth, setLeftWidth] = useState(245)
  const [rightWidth, setRightWidth] = useState(320)

  const resizeRef = useRef<{
    side: 'left' | 'right'
    startX: number
    startWidth: number
  } | null>(null)

  function startResize(
    side: 'left' | 'right',
    event: ReactPointerEvent<HTMLDivElement>
  ) {
    event.preventDefault()
    event.currentTarget.setPointerCapture(event.pointerId)

    resizeRef.current = {
      side,
      startX: event.clientX,
      startWidth: side === 'left' ? leftWidth : rightWidth,
    }
  }

  function moveResize(event: ReactPointerEvent<HTMLDivElement>) {
    if (!resizeRef.current) return

    const { side, startX, startWidth } = resizeRef.current
    const delta = event.clientX - startX

    if (side === 'left') {
      setLeftWidth(Math.min(320, Math.max(180, startWidth + delta)))
    } else {
      setRightWidth(Math.min(480, Math.max(280, startWidth - delta)))
    }
  }

  function stopResize() {
    resizeRef.current = null
  }

  
  async function fetchCart(authToken: string) {
    const response = await fetch('http://127.0.0.1:8000/api/cart', {
      headers: {
        Authorization: `Bearer ${authToken}`,
      },
    })

    if (!response.ok) {
      throw new Error('Failed to fetch cart')
    }

    const data = await response.json()

    setCart(
      data.items.map((item: any) => ({
        id: item.id,
        dish_id: item.dish_id,
        name: item.dish_name,
        price: item.unit_price,
        quantity: item.quantity,
      }))
    )
  }
  useEffect(() => {
  const savedToken = sessionStorage.getItem('twiggy_token')

  if (!savedToken) return
  const authToken = savedToken

  async function restoreSession() {
    try {
      const response = await fetch('http://127.0.0.1:8000/api/profile', {
        headers: {
          Authorization: `Bearer ${authToken}`,
        },
      })

      if (!response.ok) throw new Error('Session expired')

      setToken(authToken)
      await fetchCart(authToken)
    } catch {
      sessionStorage.removeItem('twiggy_token')
      setToken(null)
      setCart([])
    }
  }

  restoreSession()
}, [])

async function handleAuthenticated(authToken: string) {
  sessionStorage.setItem('twiggy_token', authToken)
  setToken(authToken)

  try {
    await fetchCart(authToken)
  } catch (error) {
    console.error('Cart loading failed:', error)
  }
}
  

async function sendMessage() {
  const userMessage = message.trim()

  if (!userMessage || isLoading) return

  setMessages(prev => [
    ...prev,
    { role: 'user', text: userMessage },
  ])

  setMessage('')
  setActivityText('Connecting to Twiggy Genie...')
  setIsLoading(true)
  setToolActivities([])

  try {
    if (!token) throw new Error('Please log in first')
      const authToken = token

    const response = await fetch(
      'http://127.0.0.1:8000/api/agent/chat',
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${authToken}`,
        },
        body: JSON.stringify({
          message: userMessage,
          history: messages.slice(-12).map(item => ({
            role: item.role,
            content: item.text,
          })),
          pending_confirmation_id: pendingConfirmationId,
          pending_high_value_confirmation: pendingHighValueConfirmation,
        }),
      },
    )

    if (!response.ok) {
      const errorData = await response.json()
      throw new Error(
        errorData.detail || 'Chat request failed'
      )
    }

    if (!response.body) {
      throw new Error('Streaming response is unavailable.')
    }

    const reader = response.body.getReader()
    const decoder = new TextDecoder()

    let buffer = ''
    let finalReply = ''

    const toolLabels: Record<string, string> = {
      search_restaurants: 'Searching restaurants...',
      get_menu: 'Checking restaurant menus...',
      add_to_cart: 'Adding item to your cart...',
      view_cart: 'Checking your cart...',
      update_cart_item: 'Updating your cart...',
      remove_cart_item: 'Removing item from your cart...',
      preview_order: 'Preparing your order preview...',
      place_order: 'Placing your order...',
      track_order: 'Checking order status...',
      cancel_order: 'Cancelling your order...',
    }

    while (true) {
      const { value, done } = await reader.read()

      if (done) break

      buffer += decoder.decode(value, { stream: true })

      const events = buffer.split('\n\n')
      buffer = events.pop() || ''

      for (const event of events) {
        const dataLine = event
          .split('\n')
          .find(line => line.startsWith('data: '))

        if (!dataLine) continue

        const eventData = JSON.parse(
          dataLine.slice(6)
        )

        if (eventData.type === 'tool_start') {
          const label =
            toolLabels[eventData.tool] ||
            `Using ${eventData.tool}...`

          setActivityText(label)

          setToolActivities(prev => [
            ...prev.map(item => ({
              ...item,
              status: 'done' as const,
            })),
            {
              tool: eventData.tool,
              label,
              status: 'running',
            },
          ])
        }

        if (eventData.type === 'done') {
          finalReply = eventData.reply

          if ('pending_confirmation_id' in eventData) {
            setPendingConfirmationId(
              eventData.pending_confirmation_id || null
            )
          }

          if ('pending_high_value_confirmation' in eventData) {
            setPendingHighValueConfirmation(
              Boolean(eventData.pending_high_value_confirmation)
            )
          }

          setToolActivities(prev =>
            prev.map(item => ({
              ...item,
              status: 'done',
            }))
          )
        }

        if (eventData.type === 'error') {
          throw new Error(eventData.message)
        }
      }
    }

    if (!finalReply) {
      throw new Error('The AI response was not received.')
    }

    await fetchCart(authToken)

    setMessages(prev => [
      ...prev,
      { role: 'assistant', text: finalReply },
    ])

  } catch (error) {
    const errorMessage =
      error instanceof Error
        ? error.message
        : 'Something went wrong'

    setMessages(prev => [
      ...prev,
      { role: 'assistant', text: `Error: ${errorMessage}` },
    ])

  } finally {
    setIsLoading(false)
  }
}


  async function changeQuantity(id: string, amount: number) {
    const item = cart.find(item => item.id === id)
    if (!item || !token) return

    const newQuantity = item.quantity + amount

    try {
      if (newQuantity <= 0) {
        await removeItem(id)
        return
      }

      const response = await fetch(
        `http://127.0.0.1:8000/api/cart/items/${id}`,
        {
          method: 'PATCH',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify({ quantity: newQuantity }),
        }
      )

      if (!response.ok) throw new Error('Quantity update failed')

      await fetchCart(token)
    } catch (error) {
      console.error(error)
    }
  }

async function removeItem(id: string) {
  if (!token) return

  try {
    const response = await fetch(
      `http://127.0.0.1:8000/api/cart/items/${id}`,
      {
        method: 'DELETE',
        headers: {
          Authorization: `Bearer ${token}`,
        },
      }
    )

    if (!response.ok) throw new Error('Item removal failed')

    await fetchCart(token)
  } catch (error) {
    console.error(error)
  }
}
  if (!token) {
    return <AuthScreen onAuthenticated={handleAuthenticated} />
  }

  return (
    <div className="h-screen bg-[#faf8f5] text-[#29251f] flex overflow-hidden">
      {profileOpen && token && (
        <ProfilePanel
          token={token}
          onClose={() => setProfileOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        style={{ width: leftWidth, flexShrink: 0 }}
        className="hidden md:flex bg-white border-r border-stone-200 flex-col p-5"
      >
        <div className="flex items-center gap-3 mb-10">
          <div className="w-10 h-10 rounded-xl bg-orange-500 flex items-center justify-center text-white text-xl">🍊</div>
          <div>
            <h1 className="font-bold text-lg tracking-tight">Twiggy Genie</h1>
            <p className="text-[10px] text-stone-400 uppercase tracking-widest">AI food assistant</p>
          </div>
        </div>

        <button className="flex items-center gap-3 bg-orange-500 hover:bg-orange-600 text-white rounded-xl p-3 text-sm font-semibold transition">
          <Plus size={18} /> New conversation
        </button>

        <p className="text-xs text-stone-400 font-semibold mt-9 mb-3 uppercase tracking-wider">Workspace</p>
        <button className="flex items-center gap-3 text-sm bg-orange-50 text-orange-700 rounded-lg p-3">
          <MessageSquare size={17} /> Current conversation
        </button>

        <div className="mt-auto border-t border-stone-100 pt-5">
          <button
            onClick={() => setProfileOpen(true)}
            className="flex items-center gap-3 w-full text-left mb-3"
          >
            <div className="w-9 h-9 rounded-full bg-orange-100 text-orange-700 flex items-center justify-center font-bold">
              B
            </div>
            <div>
              <p className="text-sm font-semibold">My account</p>
              <p className="text-xs text-stone-400">View and edit profile</p>
            </div>
          </button>

          <button
            onClick={() => {
              sessionStorage.removeItem('twiggy_token')
              setToken(null)
              setCart([])
              setPendingConfirmationId(null)
              setPendingHighValueConfirmation(false)
              setProfileOpen(false)
            }}
            className="text-sm text-red-500 hover:text-red-700"
          >
            Log out
          </button>
        </div>
      </aside>
      <div
        role="separator"
        aria-label="Resize navigation sidebar"
        className="hidden md:block w-1 shrink-0 cursor-col-resize bg-stone-200 hover:bg-orange-400 active:bg-orange-500 transition-colors"
        onPointerDown={e => startResize('left', e)}
        onPointerMove={moveResize}
        onPointerUp={stopResize}
        onPointerCancel={stopResize}
      />

      {/* Main chat */}
      <main className="flex-1 min-w-0 flex flex-col">
        <header className="h-[68px] bg-white border-b border-stone-200 px-5 md:px-8 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="md:hidden w-9 h-9 rounded-xl bg-orange-500 flex items-center justify-center text-white">🍊</div>
            <div>
              <h2 className="font-semibold text-sm">Food ordering assistant</h2>
              <p className="text-xs text-emerald-600 flex items-center gap-1"><span className="w-1.5 h-1.5 bg-emerald-500 rounded-full" /> Assistant interface ready</p>
            </div>
          </div>
          <div className="flex items-center gap-2 text-xs text-stone-500 bg-stone-50 px-3 py-2 rounded-lg">
            <MapPin size={14} /> Bengaluru
          </div>
        </header>

        <div className="flex-1 overflow-y-auto px-4 md:px-10 py-8">
          <div className="max-w-3xl mx-auto">
            <div className="mb-8">
              <p className="text-orange-600 text-xs font-bold uppercase tracking-widest mb-2">Your personal food genie</p>
              <h2 className="text-3xl md:text-4xl font-bold tracking-tight">What are we eating today?</h2>
              <p className="text-stone-500 mt-2 text-sm">Discover restaurants, explore menus and order with AI.</p>
            </div>

            <div className="space-y-5">
              {messages.map((item, index) => (
                <div key={index} className={`flex gap-3 ${item.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                  {item.role === 'assistant' && (
                    <div className="w-9 h-9 shrink-0 rounded-xl bg-orange-100 text-orange-600 flex items-center justify-center">
                      <Bot size={19} />
                    </div>
                  )}
                  <div className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-6 ${
                    item.role === 'user'
                      ? 'bg-orange-500 text-white rounded-br-sm'
                      : 'bg-white border border-stone-200 rounded-bl-sm'
                  }`}>
                    {item.role === 'assistant' ? (
                      <div className="markdown-content">
                        <ReactMarkdown remarkPlugins={[remarkGfm]}>
                          {item.text}
                        </ReactMarkdown>
                      </div>
                    ) : (
                      item.text
                    )}
                  </div>
                </div>
              ))}
            
                            
              {isLoading && (
                <div className="flex gap-3 justify-start">
                  <div className="w-9 h-9 shrink-0 rounded-xl bg-orange-100 text-orange-600 flex items-center justify-center">
                    <Bot size={19} />
                  </div>

                  <div className="bg-white border border-stone-200 rounded-2xl rounded-bl-sm px-4 py-3 min-w-[250px]">
                    <p className="text-xs font-semibold text-stone-600 mb-3">
                      TWIGGY GENIE IS WORKING
                    </p>

                    <div className="space-y-3">
                      {toolActivities.map((item, index) => (
                        <div key={`${item.tool}-${index}`} className="flex items-center gap-2">
                          {item.status === 'done' ? (
                            <span className="text-emerald-500">✓</span>
                          ) : (
                            <LoaderCircle
                              size={15}
                              className="text-orange-500 animate-spin"
                            />
                          )}

                          <span className="text-sm text-stone-600">
                            {item.label}
                          </span>
                        </div>
                      ))}

                      {toolActivities.length === 0 && (
                        <div className="flex items-center gap-2">
                          <LoaderCircle
                            size={15}
                            className="text-orange-500 animate-spin"
                          />
                          <span className="text-sm text-stone-500">
                            {activityText}
                          </span>
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              )}
            </div>


            {/* Restaurant recommendations */}
            <div className="mt-8">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-bold text-sm">Popular around Bengaluru</h3>
                <span className="text-xs text-stone-400">Sample restaurants</span>
              </div>
              <div className="grid sm:grid-cols-3 gap-3">
                {restaurants.map(restaurant => (
                  <div key={restaurant.id} className="bg-white border border-stone-200 rounded-2xl p-4 hover:border-orange-300 transition">
                    <div className="text-3xl mb-3">{restaurant.emoji}</div>
                    <h4 className="font-semibold text-sm">{restaurant.name}</h4>
                    <p className="text-xs text-stone-400 mt-1">{restaurant.cuisine}</p>
                    <div className="flex items-center justify-between mt-4 text-xs">
                      <span>⭐ {restaurant.rating}</span>
                      <span className="text-stone-500">{restaurant.time}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Tool activity preview */}
            <div className="mt-6 bg-white border border-stone-200 rounded-xl p-4">
              <div className="flex items-center gap-2 text-xs font-semibold text-stone-600">
                <Sparkles size={15} className="text-orange-500" /> MCP TOOL ACTIVITY
              </div>
              <p className="text-xs text-stone-400 mt-2">Tool activity will appear here when the AI connects to the MCP server.</p>
            </div>
          </div>
        </div>

        {/* Message composer */}
        <div className="p-4 md:px-10 bg-[#faf8f5]">
          <div className="max-w-3xl mx-auto">
            <div className="bg-white border border-stone-200 rounded-2xl p-2 flex items-center gap-2 shadow-sm focus-within:border-orange-400">
              <input
                value={message}
                onChange={e => setMessage(e.target.value)}
                onKeyDown={e => e.key === 'Enter' && sendMessage()}
                placeholder="Ask Twiggy Genie to find your favourite food..."
                className="flex-1 min-w-0 px-3 py-3 text-sm outline-none bg-transparent"
              />
              
              <button
                onClick={sendMessage}
                disabled={isLoading || !message.trim()}
                className="bg-orange-500 hover:bg-orange-600 disabled:bg-stone-300 text-white rounded-xl p-3 transition"
              >
                <Send size={17} />
              </button>
            </div>
            <p className="text-center text-[10px] text-stone-400 mt-2">Twiggy Genie can make mistakes. Check your order before confirming.</p>
          </div>
        </div>
      </main>

      {/* Cart panel */}
      <aside
        style={{ width: rightWidth, flexShrink: 0 }}
        className="hidden lg:flex bg-white border-l border-stone-200 flex-col"
      >
        <div className="h-[68px] px-5 border-b border-stone-200 flex items-center justify-between">
          <div className="flex items-center gap-2 font-bold">
            <ShoppingBag size={19} className="text-orange-500" /> Your cart
          </div>
          <span className="text-xs bg-orange-100 text-orange-700 rounded-full px-2.5 py-1 font-semibold">{totalItems} items</span>
        </div>

        <div className="flex-1 overflow-y-auto p-5">
          {cart.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center">
              <div className="w-16 h-16 bg-orange-50 rounded-full flex items-center justify-center text-orange-400 mb-4">
                <ShoppingBag size={28} />
              </div>
              <p className="font-semibold text-sm">Your cart is empty</p>
              <p className="text-xs text-stone-400 mt-2">Ask Genie to find something delicious!</p>
            </div>
          ) : (
            <div className="space-y-4">
              {cart.map(item => (
                <div key={item.id} className="border-b border-stone-100 pb-4">
                  <div className="flex gap-3">
                    <div className="w-12 h-12 bg-orange-50 rounded-xl flex items-center justify-center text-2xl">
                      🍽️
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-semibold">{item.name}</p>
                      
                      <p className="text-sm font-bold mt-2">₹{item.price * item.quantity}</p>
                    </div>
                    <button onClick={() => removeItem(item.id)} className="text-stone-300 hover:text-red-500 h-fit">
                      <Trash2 size={16} />
                    </button>
                  </div>
                  <div className="flex items-center gap-3 mt-3 ml-[60px]">
                    <button onClick={() => changeQuantity(item.id, -1)} className="w-7 h-7 rounded-lg border border-stone-200 flex items-center justify-center hover:bg-stone-50"><Minus size={13} /></button>
                    <span className="text-xs font-semibold w-4 text-center">{item.quantity}</span>
                    <button onClick={() => changeQuantity(item.id, 1)} className="w-7 h-7 rounded-lg border border-stone-200 flex items-center justify-center hover:bg-stone-50"><Plus size={13} /></button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="border-t border-stone-200 p-5">
          <div className="flex justify-between text-sm text-stone-500 mb-2">
            <span>Subtotal</span><span>₹{subtotal}</span>
          </div>
          <div className="flex justify-between text-sm text-stone-500 mb-3">
            <span>Delivery fee</span><span>₹{cart.length ? 40 : 0}</span>
          </div>
          <div className="flex justify-between font-bold text-base border-t border-stone-100 pt-3">
            <span>Total</span><span>₹{subtotal + (cart.length ? 40 : 0)}</span>
          </div>
          <button disabled={cart.length === 0} className="w-full mt-5 bg-orange-500 hover:bg-orange-600 disabled:bg-stone-200 disabled:text-stone-400 text-white rounded-xl py-3 font-semibold text-sm transition">
            Review order <ChevronRight size={16} className="inline ml-1" />
          </button>
          <p className="text-[10px] text-stone-400 text-center mt-3">You'll confirm before your order is placed.</p>
        </div>
      </aside>
      <div
        role="separator"
        aria-label="Resize cart panel"
        className="hidden lg:block w-1 shrink-0 cursor-col-resize bg-stone-200 hover:bg-orange-400 active:bg-orange-500 transition-colors"
        onPointerDown={e => startResize('right', e)}
        onPointerMove={moveResize}
        onPointerUp={stopResize}
        onPointerCancel={stopResize}
      />
    </div>
  )
}

export default App

