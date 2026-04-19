import { useState, useEffect } from 'react';
import axios from 'axios';
import { supabase } from '../supabaseClient';

export function useApproval() {
  const [pending, setPending] = useState([]);

  const fetchPending = async () => {
    try {
      const res = await axios.get('/api/approval/pending');
      setPending(res.data.pending);
    } catch (err) {
      console.error("Failed to fetch approvals:", err);
    }
  };

  useEffect(() => {
    fetchPending();

    // Supabase Real-time Subscription
    const channel = supabase
      .channel('approval-changes')
      .on(
        'postgres_changes', 
        { event: '*', schema: 'public', table: 'approval_queue' }, 
        (payload) => {
          console.log('Realtime update received:', payload);
          fetchPending(); // Refresh list on any change
        }
      )
      .subscribe();

    return () => {
      supabase.removeChannel(channel);
    };
  }, []);

  return { pending };
}
